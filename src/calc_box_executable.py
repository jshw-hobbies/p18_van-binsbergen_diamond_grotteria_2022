"""Executable box rates: lending at the asks and borrowing at the bids.

Domain D (extension, issue #17). Stage: calc.

The paper prices box spreads at mid quotes, which nobody can trade at. This
module prices them at executable quotes instead, to test whether the ~40bp
convenience yield survives trading costs: is the Treasury yield below the rate a
lender can actually earn on a box?

Input
-----
``DATA_DIR/clean_option_pairs.parquet`` (from ``clean_options``).

Output
------
``DATA_DIR/box_executable_by_expiry.parquet``. Grain: date x index x exdate x
min_rel_width. Columns: ``days, ttm, rate_mid, rate_lend, rate_borrow, n_pairs``.

Method
------
For each date, index and expiry, form every strike pair K_lo < K_hi. A box on
the pair pays W = K_hi - K_lo at expiry, and costs today:

- at mids:          C_lo - P_lo - C_hi + P_hi
- buying (lending): C_lo,ask - P_lo,bid - C_hi,bid + P_hi,ask
- selling (borrowing): C_lo,bid - P_lo,ask - C_hi,ask + P_hi,bid

Buying pays the ask on the two legs bought (C_lo, P_hi) and receives the bid on
the two legs sold (P_lo, C_hi), so it is the dearest price and gives the lowest
rate. Each price converts to a rate r = ln(W / price) / ttm, continuously
compounded on ACT/365. With the mid prices, the median of these rates is the
paper's Theil-Sen estimate (the median pairwise discount factor, converted).

Box width matters once costs enter: the four legs' spreads cost about the same
whatever W is, so narrow boxes carry a large cost per dollar and real traders
use wide ones. Only pairs whose relative width W / ((K_lo + K_hi) / 2) is at
least ``min_rel_width`` are kept. The main threshold, 20%, follows market
practice: Cboe notes SPX boxes often trade 1000 points wide, about 20-25% of the
index in 2023. 10% and 30% are reported as sensitivity checks. A date and expiry
needs at least ``MIN_PAIRS`` qualifying pairs, or it is dropped.

These thresholds were fixed before the module was first run on real data.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
CLEAN_OPTION_PAIRS = DATA_DIR / "clean_option_pairs.parquet"
BOX_EXECUTABLE = DATA_DIR / "box_executable_by_expiry.parquet"

MIN_REL_WIDTH_MAIN = 0.20  # main threshold: about Cboe's 1000-point boxes in 2023
MIN_REL_WIDTHS = (0.10, 0.20, 0.30)  # main threshold plus sensitivity checks
MIN_PAIRS = 5  # fewer qualifying pairs than this: the date and expiry is dropped

GROUP = ["date", "index", "exdate"]
QUOTES = [f"{cp}_{q}" for cp in ("call", "put") for q in ("bid", "ask", "mid")]


def pair_box_rates(chain, ttm):
    """Box rates for every strike pair in one date, index and expiry.

    ``chain`` has one row per strike, with ``strike`` and the bid, ask and mid of
    the call and put. Returns one row per pair K_lo < K_hi, with ``rel_width``,
    ``rate_mid``, ``rate_lend`` and ``rate_borrow``. A pair whose box price is
    not positive gets NaN for that rate.
    """
    chain = chain.sort_values("strike")
    k = chain["strike"].to_numpy()
    c = {q: chain[f"call_{q}"].to_numpy() for q in ("bid", "ask", "mid")}
    p = {q: chain[f"put_{q}"].to_numpy() for q in ("bid", "ask", "mid")}
    lo, hi = np.triu_indices(len(k), 1)  # every pair with k[lo] < k[hi]

    width = k[hi] - k[lo]
    prices = {
        "mid": c["mid"][lo] - p["mid"][lo] - c["mid"][hi] + p["mid"][hi],
        # Buy C_lo and P_hi at the ask; sell P_lo and C_hi at the bid.
        "lend": c["ask"][lo] - p["bid"][lo] - c["bid"][hi] + p["ask"][hi],
        # Sell C_lo and P_hi at the bid; buy P_lo and C_hi at the ask.
        "borrow": c["bid"][lo] - p["ask"][lo] - c["ask"][hi] + p["bid"][hi],
    }
    out = {"rel_width": width / ((k[lo] + k[hi]) / 2)}
    for name, price in prices.items():
        with np.errstate(divide="ignore", invalid="ignore"):
            out[f"rate_{name}"] = np.where(
                price > 0, np.log(width / price) / ttm, np.nan
            )
    return pd.DataFrame(out)


def executable_rates(pairs, min_rel_widths=MIN_REL_WIDTHS, min_pairs=MIN_PAIRS):
    """Median mid, lending and borrowing rates per date, index, expiry and threshold.

    For each threshold, only pairs at least that wide (relative to their strike
    level) count, and a date and expiry with fewer than ``min_pairs`` of them is
    dropped.
    """
    rows = []
    for (date, index, exdate), chain in pairs.groupby(GROUP, sort=True):
        days, ttm = chain["days"].iloc[0], chain["ttm"].iloc[0]
        rates = pair_box_rates(chain, ttm)
        for min_rel_width in min_rel_widths:
            wide = rates[rates["rel_width"] >= min_rel_width]
            if len(wide) < min_pairs:
                continue
            rows.append(
                {
                    "date": date,
                    "index": index,
                    "exdate": exdate,
                    "min_rel_width": min_rel_width,
                    "days": days,
                    "ttm": ttm,
                    "rate_mid": wide["rate_mid"].median(),
                    "rate_lend": wide["rate_lend"].median(),
                    "rate_borrow": wide["rate_borrow"].median(),
                    "n_pairs": len(wide),
                }
            )
    return pd.DataFrame(rows)


def main():
    """Read the cleaned pairs, compute executable box rates, and write them."""
    pairs = pd.read_parquet(
        CLEAN_OPTION_PAIRS, columns=GROUP + ["days", "ttm", "strike"] + QUOTES
    )
    rates = executable_rates(pairs)
    rates.to_parquet(BOX_EXECUTABLE, index=False)
    print(
        f"[calc_box_executable] {len(pairs):,} pairs -> {len(rates):,} rows "
        f"in {BOX_EXECUTABLE}"
    )


if __name__ == "__main__":
    main()
