"""Pull CRSP Treasury daily quotes and issue information from WRDS, bills included.

Domain C (Treasuries and monetary policy). Stage: pull.

What it pulls
-------------
``crspm.tfz_dly`` (daily quotes) and ``crspm.tfz_iss`` (issue information), from
``START_DATE`` to ``END_DATE``, filtered in SQL, over ONE WRDS connection (so one
Duo push).

Which issues: noncallable bonds and notes (``itype`` 1 and 2, as documented in
HW2) and bills. HW2's ``itype IN (1, 2)`` excludes bills, and the 6-month spread
of Table 11 needs them. The ``itype`` code of bills is not assumed. The pull first
reads a summary of ``tfz_iss`` by ``itype`` (for the issues maturing from
``START_DATE`` on), treats every type whose longest original maturity is at most
``MAX_BILL_DAYS`` days as bills, prints the summary and the choice, and aborts if
no type qualifies.

Outputs
-------
Raw, nothing derived. ``tdbid`` and ``tdask`` are clean prices: the dirty price is
their mean plus ``tdaccint``.

- ``DATA_DIR/crsp_tfz_dly.parquet``: ``kytreasno, kycrspid, caldt, tdbid, tdask,
  tdaccint, tdyld, tdduratn, tdretnua``.
- ``DATA_DIR/crsp_tfz_iss.parquet``: ``kytreasno, kycrspid, tcusip, tdatdt,
  tmatdt, tcouprt, itype, tfcaldt``.

Notes
-----
- CRSP replaces the paper's GovPX data. STRIPS are not in CRSP.
- The number of rows is counted first, and the pull stops above ``MAX_ROWS``. The
  limit was set before the first pull.
- ``calc_runness`` and ``with_issue_info`` prepare the on-the-run status that
  ``calc_treasury_arbitrage`` uses. They are pure functions, tested offline.

Reuse: HW2 ``src/pull_CRSP_treasury.py`` (the table and column names, and
``calc_runness``).
"""

from pathlib import Path

import pandas as pd

from settings import END_DATE, START_DATE, config

DATA_DIR = config("DATA_DIR")
WRDS_USERNAME = config("WRDS_USERNAME", default="", cast=str)

DAILY_FILE = "crsp_tfz_dly.parquet"
ISSUE_FILE = "crsp_tfz_iss.parquet"

NOTE_BOND_ITYPES = (1, 2)  # noncallable bonds and notes, as documented in HW2
MAX_BILL_DAYS = 400  # a type whose longest original maturity is at most this: bills
MAX_ROWS = 10_000_000  # the pull stops above this many daily rows

DAILY_COLUMNS = (
    "kytreasno, kycrspid, caldt, tdbid, tdask, tdaccint, tdyld, tdduratn, tdretnua"
)
ISSUE_COLUMNS = "kytreasno, kycrspid, tcusip, tdatdt, tmatdt, tcouprt, itype, tfcaldt"


def itype_list(itypes):
    """The SQL list ``(1, 2, ...)`` of issue types, from integers only."""
    return "(" + ", ".join(str(int(i)) for i in itypes) + ")"


def summary_query(start_date):
    """One row per issue type: how many issues and their original maturities."""
    return f"""
    SELECT itype, COUNT(*) AS n_issues, MIN(tdatdt) AS first_dated,
           MAX(tdatdt) AS last_dated,
           MIN(tmatdt - tdatdt) AS min_days, MAX(tmatdt - tdatdt) AS max_days
    FROM crspm.tfz_iss
    WHERE tmatdt >= '{start_date}'
    GROUP BY itype
    ORDER BY itype
    """


def daily_query(itypes, start_date, end_date, count_only=False):
    """The daily quotes of the chosen issue types, or just how many rows."""
    select = "COUNT(*) AS n" if count_only else DAILY_COLUMNS
    return f"""
    SELECT {select}
    FROM crspm.tfz_dly
    WHERE caldt BETWEEN '{start_date}' AND '{end_date}'
      AND kytreasno IN (
          SELECT kytreasno FROM crspm.tfz_iss WHERE itype IN {itype_list(itypes)}
      )
    """


def issue_query(itypes, start_date):
    """The issue information of the chosen types, for issues maturing in the sample."""
    return f"""
    SELECT {ISSUE_COLUMNS}
    FROM crspm.tfz_iss
    WHERE itype IN {itype_list(itypes)} AND tmatdt >= '{start_date}'
    """


def choose_itypes(summary):
    """Notes and bonds, plus every type that looks like bills; abort if none does."""
    summary = summary.copy()
    summary["max_days"] = pd.to_numeric(summary["max_days"])
    short = summary[summary["max_days"] <= MAX_BILL_DAYS]
    bills = sorted(set(short["itype"].astype(int)) - set(NOTE_BOND_ITYPES))
    if not bills:
        raise SystemExit(
            "ABORTING: no issue type has a longest original maturity of at most "
            f"{MAX_BILL_DAYS} days, so there are no bills. Nothing was downloaded."
        )
    return tuple(sorted(set(NOTE_BOND_ITYPES) | set(bills)))


def assert_not_too_big(n_rows, limit=MAX_ROWS):
    """Abort if the daily pull would have more than ``limit`` rows."""
    if n_rows > limit:
        raise SystemExit(
            f"ABORTING: the daily pull would have {n_rows:,} rows, above the limit "
            f"of {limit:,}. Nothing was downloaded."
        )


def pull_crsp_treasury(
    start_date=START_DATE, end_date=END_DATE, wrds_username=WRDS_USERNAME
):
    """Pull the daily quotes and the issue information over one WRDS connection."""
    import wrds

    db = wrds.Connection(wrds_username=wrds_username)
    try:
        summary = db.raw_sql(summary_query(start_date))
        print("Issue types maturing from", start_date, "on:")
        print(summary.to_string(index=False))
        itypes = choose_itypes(summary)
        print("Issue types pulled (notes, bonds and bills):", itypes)
        count = db.raw_sql(daily_query(itypes, start_date, end_date, count_only=True))
        n_rows = int(count["n"].iloc[0])
        print(f"Daily rows to pull: {n_rows:,}")
        assert_not_too_big(n_rows)
        daily = db.raw_sql(
            daily_query(itypes, start_date, end_date), date_cols=["caldt"]
        )
        issues = db.raw_sql(
            issue_query(itypes, start_date), date_cols=["tdatdt", "tmatdt", "tfcaldt"]
        )
    finally:
        db.close()
    return daily, issues


def with_issue_info(daily, issues):
    """Daily quotes joined with their issue, plus the dirty price and original maturity.

    ``original_maturity`` is the original term in years, rounded, as in HW2.
    """
    out = daily.merge(issues, on=["kytreasno", "kycrspid"], how="inner")
    out["price"] = (out["tdbid"] + out["tdask"]) / 2.0 + out["tdaccint"]
    days = (pd.to_datetime(out["tmatdt"]) - pd.to_datetime(out["tdatdt"])).dt.days
    out["original_maturity"] = (days / 365.0).round()
    return out


def calc_runness(data):
    """Runness of each issue on each day: 0 is on-the-run, 1 first off-the-run.

    Within a day and an original maturity, issues are ranked by their dated date,
    newest first. Following Gurkaynak, Sack and Wright (2007), only quotes from 1980
    on are ranked; earlier rows get 0. Returns a copy with a ``run`` column.
    """
    out = data.copy()
    out["run"] = 0
    recent = out[out["caldt"] >= pd.Timestamp("1980-01-01")]
    ordered = recent.sort_values(by=["caldt", "original_maturity", "tdatdt"])
    ranks = (
        ordered.groupby(["caldt", "original_maturity"])["tdatdt"].rank(
            method="first", ascending=False
        )
        - 1
    )
    out.loc[ranks.index, "run"] = ranks
    return out


def load_crsp_tfz_dly(data_dir=DATA_DIR):
    """Load ``crsp_tfz_dly.parquet`` from ``data_dir``."""
    return pd.read_parquet(Path(data_dir) / DAILY_FILE)


def load_crsp_tfz_iss(data_dir=DATA_DIR):
    """Load ``crsp_tfz_iss.parquet`` from ``data_dir``."""
    return pd.read_parquet(Path(data_dir) / ISSUE_FILE)


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    daily, issues = pull_crsp_treasury()
    daily.to_parquet(DATA_DIR / DAILY_FILE, index=False)
    issues.to_parquet(DATA_DIR / ISSUE_FILE, index=False)
    print(
        f"Saved {len(daily):,} daily rows ({daily['caldt'].min():%Y-%m-%d} to "
        f"{daily['caldt'].max():%Y-%m-%d}) and {len(issues):,} issues "
        f"to {DATA_DIR}"
    )
