"""Treasury market spreads for Table 11, from CRSP Treasury quotes and the GSW curve.

Domain C (Treasuries and monetary policy). Stage: calc.

Status: the 6-month spread is implemented here. The on-the-run and notes-versus-bonds
spreads need the GSW model yield and are not in this module yet.

Inputs
------
``DATA_DIR/crsp_tfz_dly.parquet`` and ``crsp_tfz_iss.parquet`` (from
``pull_crsp_treasury``), and ``gsw_yield_curve.parquet`` (from ``pull_gsw``, needed
by the model-based spreads only).

Output
------
``DATA_DIR/treasury_spreads.parquet`` (long). Grain: date x spread. Column:
``value_bp``, in basis points (a yield difference of 0.0010 is 10).

Spreads
-------
CRSP replaces the paper's GovPX data.

- ``six_month``: notes and bonds maturing within 6 months, against bills with the same
  maturity date. The daily median of the continuously compounded yield difference,
  note or bond minus bill.
- On-the-run: the most recently issued 10-year note's yield minus its GSW-model
  yield. Not implemented yet.
- Notes vs bonds: among securities with 3 to 10 years left, the median model
  residual of notes minus that of bonds. Bonds are those with an original
  maturity over 10 years. Not implemented yet.
- STRIPS: not in CRSP. Use Bloomberg or drop it (ask the professor).

The 6-month spread
------------------
A note or bond with 30 to 180 days left has one cash flow left: its last coupon and
the principal, paid at maturity (coupons are six months apart, so the one before it
has been paid). So no model is needed. With ``price`` the dirty price (mid of bid and
ask plus accrued interest, from ``with_issue_info``), ``cash_flow`` = 100 + coupon / 2
(the coupon rate ``tcouprt`` is in percent a year; a bill has no coupon) and ``days``
the days to maturity, the continuously compounded yield is
``ln(cash_flow / price) / (days / 365)``.

Securities with fewer than 30 days left are dropped, because a few days of rounding in
the quote turn into a large yield. At most 180 days keeps the last coupon date in the
past whatever the length (181 to 184 days) of the coupon period.

Each note or bond is compared with the bills that mature on the same date (the
median bill yield if there are several), on the same day. The daily value is the
median of those differences, in basis points.

Reuse: the course's ``fed_yield_curve`` repo, ``src/gsw_pricing.py``
(``actual_vs_predicted_yields``); HW2 ``calc_runness``.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from pull_crsp_treasury import (
    NOTE_BOND_ITYPES,
    load_crsp_tfz_dly,
    load_crsp_tfz_iss,
    with_issue_info,
)
from settings import config

DATA_DIR = config("DATA_DIR")
OUTPUT_FILE = "treasury_spreads.parquet"
SIX_MONTH_MIN_DAYS = 30
SIX_MONTH_MAX_DAYS = 180
DAYS_PER_YEAR = 365.0
BP = 1e4


def one_cash_flow_yields(
    data, min_days=SIX_MONTH_MIN_DAYS, max_days=SIX_MONTH_MAX_DAYS
):
    """Yields of the securities with one cash flow left, from ``with_issue_info`` rows.

    Keeps the rows with ``min_days`` to ``max_days`` days to maturity (both inclusive)
    and a positive price, and drops a note or bond with no coupon rate. Adds ``days``,
    ``cash_flow`` and ``yield_cc``, the continuously compounded yield (a decimal).
    A security is a note or bond if its ``itype`` is in ``NOTE_BOND_ITYPES``, and
    otherwise a bill.
    """
    out = data.copy()
    out["caldt"] = pd.to_datetime(out["caldt"])
    out["tmatdt"] = pd.to_datetime(out["tmatdt"])
    out["days"] = (out["tmatdt"] - out["caldt"]).dt.days
    is_note = out["itype"].isin(NOTE_BOND_ITYPES)
    keep = out["days"].between(min_days, max_days) & (out["price"] > 0)
    out = out[keep & (~is_note | out["tcouprt"].notna())].copy()
    is_note = out["itype"].isin(NOTE_BOND_ITYPES)
    coupon = out["tcouprt"].where(is_note, 0.0)
    out["cash_flow"] = 100.0 + coupon / 2.0
    out["yield_cc"] = np.log(out["cash_flow"] / out["price"]) / (
        out["days"] / DAYS_PER_YEAR
    )
    return out


def six_month_spread(data):
    """The daily 6-month spread in basis points, and the pairs behind each day.

    Returns one row per day that has at least one note or bond with a bill of the same
    maturity date: ``date``, ``value_bp`` (the median of note-or-bond yield minus bill
    yield) and ``n_pairs``.
    """
    y = one_cash_flow_yields(data)
    is_note = y["itype"].isin(NOTE_BOND_ITYPES)
    bills = y[~is_note].groupby(["caldt", "tmatdt"])["yield_cc"].median()
    bills = bills.rename("bill_yield").reset_index()
    pairs = y[is_note].merge(bills, on=["caldt", "tmatdt"], how="inner")
    pairs["spread_bp"] = (pairs["yield_cc"] - pairs["bill_yield"]) * BP
    daily = pairs.groupby("caldt")["spread_bp"].agg(["median", "size"])
    daily = daily.rename(columns={"median": "value_bp", "size": "n_pairs"})
    return daily.reset_index().rename(columns={"caldt": "date"})


def build_spreads(six_month):
    """The long output: ``date, spread, value_bp``, from the 6-month daily values."""
    out = six_month.assign(spread="six_month")[["date", "spread", "value_bp"]]
    return out.sort_values(["date", "spread"]).reset_index(drop=True)


def load_treasury_spreads(data_dir=DATA_DIR):
    """Load ``treasury_spreads.parquet`` from ``data_dir``."""
    return pd.read_parquet(Path(data_dir) / OUTPUT_FILE)


if __name__ == "__main__":
    daily = load_crsp_tfz_dly()
    issues = load_crsp_tfz_iss()
    six_month = six_month_spread(with_issue_info(daily, issues))
    spreads = build_spreads(six_month)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    spreads.to_parquet(DATA_DIR / OUTPUT_FILE, index=False)
    first, last = spreads["date"].min(), spreads["date"].max()
    print(
        f"Treasury spreads: {len(spreads):,} rows, {spreads['spread'].nunique()} "
        f"spread(s), {first:%Y-%m-%d} to {last:%Y-%m-%d}"
    )
    median, pairs = six_month["value_bp"].median(), six_month["n_pairs"].median()
    print(
        f"6-month: {len(six_month):,} days, median {median:.2f} bp, "
        f"pairs per day (median) {pairs:.0f}"
    )
