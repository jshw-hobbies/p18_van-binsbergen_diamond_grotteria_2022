"""Estimate box-spread rates for each date and expiry, then interpolate to fixed tenors.

Domain A (options panel). Stage: calc.

Input
-----
``DATA_DIR/clean_option_pairs.parquet`` (from ``clean_options``).

Outputs
-------
- ``DATA_DIR/box_rates_by_expiry.parquet``. Grain: date x index x exdate.
  Columns: ``date, index, exdate, rate_ts, rate_ols, r2_ols, se_ols,
  n_strikes, n_pairs, days, ttm``.
- ``DATA_DIR/box_rates_fixed_tenor.parquet``. Grain: date x index x tenor_m,
  for the tenors in ``TENORS_M``. Columns: ``date, index, tenor_m, rate``.
- ``DATA_DIR/box_rates_fixed_tenor_quote_rule.parquet``: the same, after the
  paper's 1.5x quote rule (a robustness check; see ``quote_rule``).

Estimator
---------
Put-call parity (WP eq. 1) makes P - C a straight line in the strike K, with
slope exp(-r T). Following the paper's Estimator 2 (WP eqs. 9-10, Theil-Sen),
for each date and expiry:

1. Form every strike pair i, j with K_i > K_j: A = N(N-1)/2 pairs.
2. Each pair is a box. Its rate is
   r_a = -ln{[(P_i - C_i) - (P_j - C_j)] / (K_i - K_j)} / T.
3. ``rate_ts`` is the median of the A rates.

A pair whose slope is zero or negative (the box costs nothing or pays to enter)
has no finite rate. It gets r_a = +inf: the rate rises without bound as the
slope falls to zero, so +inf keeps the pairs in the order the median needs.
Dropping them instead would bias the median down. If the median itself is
infinite, ``rate_ts`` is missing.

Estimator 1 (WP eqs. 2-5, OLS of P - C on K) gives ``rate_ols`` and two
diagnostics:

- ``r2_ols``: the regression's R².
- ``se_ols``: the standard error of ``rate_ols``, by the delta method,
  se(beta) / (beta T). This is "the actual standard error implied by the
  regression" of WP Figure XI, which eq. (16) approximates by
  sqrt((1/R² - 1) / (N T²)).

``n_strikes`` is N, and ``n_pairs`` is A, the number of strike pairs.

Fixed tenors
------------
For each date, index and tenor in ``TENORS_M`` (in months, so T = m / 12 years,
or 365 m / 12 days), interpolate ``rate_ts`` linearly in maturity between the
two closest expiries around the tenor (WP footnote 7): the longest one at or
below it and the shortest one at or above it. An expiry exactly at the tenor is
used as is. There is no extrapolation, and the two expiries must be at most
``MAX_GAP_DAYS`` apart; otherwise the tenor is missing that day.

Robustness: the 1.5x quote rule
-------------------------------
For the Nikkei, the paper keeps only quotes whose ask is at most 1.5 times the
bid (WP pp. 28-29). ``clean_options`` deliberately applies no spread filter to
SPX and DJX, as in the paper's main specification. This module reports the
rule's effect instead: ``quote_rule`` keeps the strikes where both legs pass,
then re-applies the depth filter, and the fixed tenors are recomputed. The rule
was chosen as a robustness check before any box rate was computed.

Units: rates are decimals, continuously compounded, with maturities on ACT/365.

Deviation from the paper: the paper estimates a rate every minute and takes the
daily median; OptionMetrics has one end-of-day best bid and offer per option,
so we estimate once per day.
"""

import time
from pathlib import Path

import numpy as np
import pandas as pd

from clean_options import CLEAN_OPTION_PAIRS, MIN_STRIKES
from settings import TENORS_M, config

DATA_DIR = config("DATA_DIR")
BOX_RATES_BY_EXPIRY = "box_rates_by_expiry.parquet"
BOX_RATES_FIXED_TENOR = "box_rates_fixed_tenor.parquet"
BOX_RATES_FIXED_TENOR_QUOTE_RULE = "box_rates_fixed_tenor_quote_rule.parquet"

## The widest gap allowed between the two expiries that bracket a tenor. SPX
## lists quarterly expiries out to about two years, then semi-annual and annual
## ones; a year covers the gaps at the long end without bridging missing data.
## A year between two expiries is 52 or 53 weeks (364 or 371 days), because
## expiries fall on the third Friday, so the cap is 53 weeks: with 365, every
## 53-week year dropped the 30-month tenor (403 SPX dates, found 2026-12-09).
## clean_options keeps expiries to MAX_DAYS = 1278 days (30 months + 365 days),
## so a 30-month bracket whose upper expiry is 1279-1284 days out is still lost:
## at most a few days in a 53-week year.
MAX_GAP_DAYS = 371
QUOTE_RULE_MAX_RATIO = 1.5  # ask at most 1.5 times the bid (WP pp. 28-29)

GROUP = ["index", "date", "exdate"]
COLUMNS = [
    "date",
    "index",
    "exdate",
    "rate_ts",
    "rate_ols",
    "r2_ols",
    "se_ols",
    "n_strikes",
    "n_pairs",
    "days",
    "ttm",
]


def pairwise_rates(strike, pc, ttm):
    """The box rate of every strike pair (WP eq. 9), for one date and expiry.

    ``strike`` must be sorted ascending with no repeats, and ``pc`` holds P - C
    at each strike. A pair whose slope is not positive gets +inf (see the
    module docstring).
    """
    lo, hi = np.triu_indices(len(strike), 1)  # every pair with strike[lo] < strike[hi]
    slope = (pc[hi] - pc[lo]) / (strike[hi] - strike[lo])
    rates = np.full(slope.shape, np.inf)
    positive = slope > 0
    rates[positive] = -np.log(slope[positive]) / ttm
    return rates


def theil_sen_rate(strike, pc, ttm):
    """The paper's Estimator 2 (WP eq. 10): the median of the pairwise rates."""
    rate = np.median(pairwise_rates(strike, pc, ttm))
    return rate if np.isfinite(rate) else np.nan


def ols_rate(strike, pc, ttm):
    """The paper's Estimator 1 (WP eqs. 2-5). Returns ``(rate, r2, se)``.

    ``se`` is the standard error of the rate, se(beta) / (beta T). A slope that
    is not positive gives a missing rate and standard error.
    """
    n = len(strike)
    k = strike - strike.mean()
    y = pc - pc.mean()
    sxx = k @ k
    beta = (k @ y) / sxx
    ssr = np.sum((y - beta * k) ** 2)
    sst = y @ y
    r2 = 1 - ssr / sst if sst > 0 else np.nan
    if beta <= 0:
        return np.nan, r2, np.nan
    se_beta = np.sqrt(ssr / (n - 2) / sxx) if n > 2 else np.nan
    return -np.log(beta) / ttm, r2, se_beta / (beta * ttm)


def estimate_by_expiry(pairs):
    """Box rates for each date, index and expiry of a ``clean_option_pairs`` frame.

    Returns one row per date x index x exdate, with the columns of
    ``box_rates_by_expiry`` (see the module docstring).
    """
    pairs = pairs.sort_values([*GROUP, "strike"], ignore_index=True)
    group_id = pairs.groupby(GROUP, sort=False).ngroup().to_numpy()
    starts = np.flatnonzero(np.diff(group_id, prepend=-1))
    ends = np.append(starts[1:], len(pairs))

    strike = pairs["strike"].to_numpy("float64")
    pc = (pairs["put_mid"] - pairs["call_mid"]).to_numpy("float64")
    ttm = pairs["ttm"].to_numpy("float64")
    if np.any((strike[1:] == strike[:-1]) & (np.diff(group_id) == 0)):
        raise ValueError("a date and expiry has a repeated strike")

    results = np.full((len(starts), 4), np.nan)
    for g, (s, e) in enumerate(zip(starts, ends)):
        k, y, t = strike[s:e], pc[s:e], ttm[s]
        results[g, 0] = theil_sen_rate(k, y, t)
        results[g, 1:] = ols_rate(k, y, t)

    n_strikes = ends - starts
    out = pairs.loc[starts, [*GROUP, "days", "ttm"]].reset_index(drop=True)
    out = out.assign(
        rate_ts=results[:, 0],
        rate_ols=results[:, 1],
        r2_ols=results[:, 2],
        se_ols=results[:, 3],
        n_strikes=n_strikes,
        n_pairs=n_strikes * (n_strikes - 1) // 2,
    )
    return out[COLUMNS]


def interpolate_tenors(by_expiry, tenors_m=TENORS_M, max_gap_days=MAX_GAP_DAYS):
    """Fixed-tenor rates by linear interpolation of ``rate_ts`` (WP footnote 7).

    For each date and index, uses the expiries with a finite ``rate_ts``. Two
    expiries with the same ``days`` (a Saturday-dated and a Friday-dated contract
    settling on the same day) are averaged. Returns one row per date x index x
    tenor_m that has a bracket, with the column ``rate``.
    """
    curve = (
        by_expiry[np.isfinite(by_expiry["rate_ts"])]
        .groupby(["index", "date", "days"], as_index=False)["rate_ts"]
        .mean()
    )
    rows = []
    for (index, date), expiries in curve.groupby(["index", "date"], sort=True):
        days = expiries["days"].to_numpy("float64")  # sorted by the groupby
        rates = expiries["rate_ts"].to_numpy()
        for tenor_m in tenors_m:
            target = 365 * tenor_m / 12
            hi = np.searchsorted(days, target)  # the first expiry at or above
            if hi < len(days) and days[hi] == target:
                rate = rates[hi]
            elif 0 < hi < len(days) and days[hi] - days[hi - 1] <= max_gap_days:
                lo = hi - 1
                weight = (target - days[lo]) / (days[hi] - days[lo])
                rate = rates[lo] + weight * (rates[hi] - rates[lo])
            else:
                continue  # no bracket: never extrapolate
            rows.append((date, index, tenor_m, rate))
    return pd.DataFrame(rows, columns=["date", "index", "tenor_m", "rate"])


def quote_rule(pairs, max_ratio=QUOTE_RULE_MAX_RATIO, min_strikes=MIN_STRIKES):
    """Robustness: keep strikes where each leg's ask is at most 1.5 times its bid.

    The paper's rule for its Nikkei options (WP pp. 28-29), applied here only as
    a robustness check: the main specification uses every midpoint, as the
    paper does for SPX and DJX. A wide quote's mid is a noisier price, so the
    rule trades sample size for precision. The depth filter (at least
    ``min_strikes`` strikes per date and expiry) is re-applied afterwards.
    """
    passes = (pairs["call_ask"] <= max_ratio * pairs["call_bid"]) & (
        pairs["put_ask"] <= max_ratio * pairs["put_bid"]
    )
    out = pairs[passes]
    depth = out.groupby(GROUP)["strike"].transform("size")
    out = out[depth >= min_strikes]
    print(f"[calc_box_rates] quote rule: {len(pairs):,} -> {len(out):,} pairs")
    return out


def summarize(by_expiry, fixed_tenor, label):
    """Print the checks of issue #7: discount factors in (0, 1], R², coverage."""
    for index, g in by_expiry.groupby("index"):
        disc = np.exp(-g["rate_ts"] * g["ttm"])
        print(
            f"[calc_box_rates] {label} {index}: {len(g):,} expiries, "
            f"{g['rate_ts'].isna().sum():,} without a rate; discount factor "
            f"<= 0 or > 1: {((disc <= 0) | (disc > 1)).sum():,}; "
            f"median R2 {g['r2_ols'].median():.7f}",  # ASCII: Windows consoles
            flush=True,
        )
    coverage = fixed_tenor.groupby(["index", "tenor_m"])["date"].nunique()
    for (index, tenor_m), n_dates in coverage.items():
        print(f"[calc_box_rates] {label} {index} {tenor_m}m: {n_dates:,} dates")


def main(data_dir=DATA_DIR):
    data_dir = Path(data_dir)
    started = time.perf_counter()
    pairs = pd.read_parquet(data_dir / CLEAN_OPTION_PAIRS)

    by_expiry = estimate_by_expiry(pairs)
    fixed_tenor = interpolate_tenors(by_expiry)
    summarize(by_expiry, fixed_tenor, "main")
    by_expiry.to_parquet(data_dir / BOX_RATES_BY_EXPIRY, index=False)
    fixed_tenor.to_parquet(data_dir / BOX_RATES_FIXED_TENOR, index=False)

    robust_by_expiry = estimate_by_expiry(quote_rule(pairs))
    robust_fixed_tenor = interpolate_tenors(robust_by_expiry)
    summarize(robust_by_expiry, robust_fixed_tenor, "quote rule")
    robust_fixed_tenor.to_parquet(
        data_dir / BOX_RATES_FIXED_TENOR_QUOTE_RULE, index=False
    )
    print(
        f"[calc_box_rates] wrote {len(by_expiry):,} expiries and "
        f"{len(fixed_tenor):,} fixed-tenor rates "
        f"({time.perf_counter() - started:.0f}s)"
    )


if __name__ == "__main__":
    main()
