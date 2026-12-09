"""Daily median relative bid-ask spreads of the options, by index and option type.

Domain D (microstructure and extension). Stage: calc.

Input
-----
``DATA_DIR/clean_option_pairs.parquet`` (from ``clean_options``).

Output
------
``DATA_DIR/bidask_daily.parquet``. Grain: date x index x cp. Column:
``med_rel_spread``, the daily median of (ask - bid) / mid.

Used in Table 7 (WP numbering): the DJX - SPX box-rate spread regressed on log
bid-ask spreads.

Method
------
Each call-put pair becomes two rows, a call (``cp = "C"``) and a put
(``cp = "P"``). Each row's relative spread is (ask - bid) / mid, a fraction (0.04
means 4%), so options with very different prices can be compared. The daily
value is the median over every strike and expiry for that date, index and cp.

Why the median, not the mean: cheap options have large relative spreads (the
minimum tick over a small mid), and a few of them would dominate a mean.
"""

from pathlib import Path

import pandas as pd

from settings import config

DATA_DIR = Path(config("DATA_DIR"))
CLEAN_OPTION_PAIRS = DATA_DIR / "clean_option_pairs.parquet"
BIDASK_DAILY = DATA_DIR / "bidask_daily.parquet"

KEYS = ["date", "index"]  # a day's spreads are pooled over strikes and expiries
LEGS = {"C": "call", "P": "put"}  # cp code -> column prefix in clean_option_pairs


def relative_spreads(pairs):
    """One row per option, with ``date``, ``index``, ``cp`` and ``rel_spread``.

    ``rel_spread`` is (ask - bid) / mid, a fraction. ``clean_options`` keeps only
    quotes with 0 < bid < ask (filter F2), so every mid is positive.
    """
    legs = []
    for cp, prefix in LEGS.items():
        bid, ask, mid = (pairs[f"{prefix}_{q}"] for q in ("bid", "ask", "mid"))
        leg = pairs[KEYS].copy()
        leg["cp"] = cp
        leg["rel_spread"] = (ask - bid) / mid
        legs.append(leg)
    return pd.concat(legs, ignore_index=True)


def daily_median_spreads(pairs):
    """Daily median spread by index and cp, over all strikes and expiries."""
    return (
        relative_spreads(pairs)
        .groupby(KEYS + ["cp"], as_index=False)["rel_spread"]
        .median()
        .rename(columns={"rel_spread": "med_rel_spread"})
    )


def main():
    """Read the cleaned pairs, compute the daily medians, and write them."""
    columns = KEYS + [f"{p}_{q}" for p in LEGS.values() for q in ("bid", "ask", "mid")]
    pairs = pd.read_parquet(CLEAN_OPTION_PAIRS, columns=columns)
    daily = daily_median_spreads(pairs)
    daily.to_parquet(BIDASK_DAILY, index=False)
    print(
        f"[calc_bidask] {len(pairs):,} pairs -> {len(daily):,} rows in {BIDASK_DAILY}"
    )


if __name__ == "__main__":
    main()
