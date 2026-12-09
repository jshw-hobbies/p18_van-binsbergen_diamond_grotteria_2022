"""Pull SPX and DJX option quotes from OptionMetrics on WRDS, one year at a time.

Domain A (options panel). Stage: pull.

What it pulls
-------------
``optionm_all.opprcd{YYYY}``, one query per index and year, for
``secid = SPX_SECID`` or ``DJX_SECID`` and dates from ``START_DATE`` to
``END_DATE`` (``settings.py``). The SQL filters by secid, date and maturity,
and selects only ``COLUMNS``. It never selects a whole ``opprcd`` table.

Maturity window
---------------
The SQL keeps ``MIN_DAYS_SQL <= exdate - date <= MAX_DAYS_SQL`` (calendar
days). Since 2016 most SPX rows are short-dated weeklies and dailies, which the
paper never uses: it drops maturities under 30 days (WP footnote 7). The window
is deliberately wider than the maturity filter F3 in ``clean_options``, on both
sides, so that F3 can be tuned without pulling again. The upper bound leaves
room for the expiry above the 30-month tenor (913 days) when the two expiries
around it are up to a year apart.

So that the filter funnel still starts from the full universe, each pull also
counts the rows for the secid and dates before the maturity window
(``rows_universe``).

Output
------
``DATA_DIR/opprcd_{SPX,DJX}_{YYYY}.parquet``: the rows as WRDS returns them, in
its row order, except that ``secid`` and ``optionid`` are cast to int (WRDS
returns them as floats). All cleaning happens in ``clean_options``; for
example, ``strike_price`` is still strike x 1000.

Each file's parquet metadata records the SQL that produced it and
``rows_universe``; read them with ``read_pull_metadata``.

``symbol``, ``am_settlement``, ``expiry_indicator`` and ``ss_flag`` are kept so
that the checks in issue #6 (how to tell SPX from SPXW; does the AM exdate move
from Saturday to Friday around 2015) run offline on these files, with no
extra WRDS connection.

Resuming without new Duo pushes
-------------------------------
Every WRDS connection sends a Duo push, there are no retry loops, and a full
pull is long. So a file that exists and was written by the same SQL is
skipped, and when every file is current the script does not connect at all
(editing a comment here reruns the doit task, but not the pull). A changed
query, such as a later ``END_DATE``, re-pulls only the files whose SQL changes.
If the connection drops, run the task again: it picks up where it stopped.

Reuse: HW3 ``src/pull_optionmetrics.py`` (one query per year on a single WRDS
connection, query builders that return SQL strings, and its SQL tested against
in-memory SQLite in ``test_pull_optionmetrics.py``).
"""

import time
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from settings import DJX_SECID, END_DATE, SPX_SECID, START_DATE, config

DATA_DIR = config("DATA_DIR")

OPTIONM_LIB = "optionm_all"
INDEXES = {"SPX": SPX_SECID, "DJX": DJX_SECID}

## Loose maturity window applied in SQL, in calendar days (see the docstring).
MIN_DAYS_SQL = 20
MAX_DAYS_SQL = 1500
## Postgres subtracts two dates as a whole number of days.
DAYS_TO_EXPIRY_SQL = "(exdate - date)"

## The columns kept, and what each is for.
COLUMNS = (
    "secid",  # security id: 108105 SPX, 102456 DJX
    "date",  # quote date
    "exdate",  # expiration date
    "cp_flag",  # C or P
    "strike_price",  # strike x 1000
    "best_bid",  # best closing bid
    "best_offer",  # best closing offer
    "volume",  # contracts traded: liquidity, for bid-ask and the extension
    "open_interest",  # open contracts: liquidity
    "optionid",  # OptionMetrics' unique contract id
    "symbol",  # e.g. "SPXW 230120C4000000": the root tells SPX from SPXW
    "am_settlement",  # 1 if AM-settled (standard SPX), 0 if PM-settled
    "ss_flag",  # special settlement: nonstandard (e.g. adjusted) contracts
    "expiry_indicator",  # weekly, daily, ... expiries
)
DATE_COLS = ["date", "exdate"]

QUERY_KEY = b"p18_query"
UNIVERSE_KEY = b"p18_rows_universe"


def years(start_date=START_DATE, end_date=END_DATE):
    """The calendar years from ``start_date`` to ``end_date`` (ISO strings)."""
    return range(int(start_date[:4]), int(end_date[:4]) + 1)


def raw_path(index, year, data_dir=DATA_DIR):
    """Where the raw quotes for one index and year are written."""
    return Path(data_dir) / f"opprcd_{index}_{year}.parquet"


def _year_window(year, start_date, end_date):
    """The part of [start_date, end_date] inside ``year``, as ISO strings.

    Clipping to the year makes each year's SQL depend only on its own dates, so
    moving ``END_DATE`` changes, and re-pulls, only the last year.
    """
    return max(start_date, f"{year}-01-01"), min(end_date, f"{year}-12-31")


def build_opprcd_query(secid, year, start_date=START_DATE, end_date=END_DATE):
    """SQL for one index and year of quotes, inside the maturity window."""
    lo, hi = _year_window(year, start_date, end_date)
    return f"""
        SELECT {", ".join(COLUMNS)}
        FROM {OPTIONM_LIB}.opprcd{year}
        WHERE secid = {int(secid)}
          AND date BETWEEN '{lo}' AND '{hi}'
          AND {DAYS_TO_EXPIRY_SQL} BETWEEN {MIN_DAYS_SQL} AND {MAX_DAYS_SQL}
    """


def build_universe_count_query(secid, year, start_date=START_DATE, end_date=END_DATE):
    """SQL counting one index and year of quotes at every maturity.

    This is the first row of the filter funnel: the rows before the SQL
    maturity window.
    """
    lo, hi = _year_window(year, start_date, end_date)
    return f"""
        SELECT COUNT(*) AS n_rows
        FROM {OPTIONM_LIB}.opprcd{year}
        WHERE secid = {int(secid)}
          AND date BETWEEN '{lo}' AND '{hi}'
    """


def write_raw(df, path, query, rows_universe):
    """Write the quotes, with the SQL and ``rows_universe`` in the metadata.

    The file is written under a temporary name and then renamed, so an
    interrupted write never leaves a file that looks complete.
    """
    table = pa.Table.from_pandas(df, preserve_index=False)
    metadata = {
        **(table.schema.metadata or {}),
        QUERY_KEY: query.encode(),
        UNIVERSE_KEY: str(int(rows_universe)).encode(),
    }
    tmp = path.with_name(path.name + ".tmp")
    pq.write_table(table.replace_schema_metadata(metadata), tmp)
    tmp.replace(path)


def read_pull_metadata(path):
    """``{"query": str, "rows_universe": int}`` for a raw file, or None.

    None means the file is missing, unreadable, or was not written by
    ``write_raw``.
    """
    try:
        metadata = pq.read_schema(path).metadata or {}
    except (OSError, pa.ArrowException):
        return None
    if QUERY_KEY not in metadata:
        return None
    return {
        "query": metadata[QUERY_KEY].decode(),
        "rows_universe": int(metadata[UNIVERSE_KEY]),
    }


def is_current(path, query):
    """True if ``path`` exists and was written by exactly this SQL."""
    metadata = read_pull_metadata(path)
    return metadata is not None and metadata["query"] == query


def _connect():
    """Open one WRDS connection. Each connection sends a Duo push."""
    import wrds

    username = config("WRDS_USERNAME")
    if not username:
        raise SystemExit("WRDS_USERNAME is empty: set it in .env (see .env.example).")
    return wrds.Connection(wrds_username=username)


def pull_all(
    start_date=START_DATE,
    end_date=END_DATE,
    indexes=INDEXES,
    data_dir=DATA_DIR,
    connect=_connect,
):
    """Pull every index-year file that is missing or was written by other SQL.

    Opens one WRDS connection, and only if there is something to pull. Returns
    the paths written. On an error it stops (no retries) and keeps the files
    already written; running it again resumes.
    """
    jobs = []
    for year in years(start_date, end_date):
        for index, secid in indexes.items():
            query = build_opprcd_query(secid, year, start_date, end_date)
            path = raw_path(index, year, data_dir)
            if not is_current(path, query):
                jobs.append((index, secid, year, query, path))
    n_files = len(indexes) * len(years(start_date, end_date))
    print(f"[pull_optionmetrics] {n_files - len(jobs)} of {n_files} files are current")
    if not jobs:
        return []

    Path(data_dir).mkdir(parents=True, exist_ok=True)
    db = connect()
    try:
        for index, secid, year, query, path in jobs:
            started = time.perf_counter()
            count_sql = build_universe_count_query(secid, year, start_date, end_date)
            rows_universe = int(db.raw_sql(count_sql)["n_rows"].iloc[0])
            # Take WRDS's chunks and concatenate them once (raw_sql's own
            # concatenation copies the growing frame at every chunk).
            chunks = list(db.raw_sql(query, date_cols=DATE_COLS, return_iter=True))
            df = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
            if df.empty:
                raise RuntimeError(
                    f"No {index} rows in {OPTIONM_LIB}.opprcd{year}: check the "
                    "secid and the dates in settings.py."
                )
            df["secid"] = df["secid"].astype("int64")
            df["optionid"] = df["optionid"].astype("int64")
            write_raw(df, path, query, rows_universe)
            print(
                f"[pull_optionmetrics] {index} {year}: {rows_universe:,} rows -> "
                f"{len(df):,} with {MIN_DAYS_SQL}-{MAX_DAYS_SQL} days to expiry "
                f"({time.perf_counter() - started:.0f}s)",
                flush=True,
            )
    finally:
        db.close()
    return [path for *_, path in jobs]


if __name__ == "__main__":
    pull_all()
