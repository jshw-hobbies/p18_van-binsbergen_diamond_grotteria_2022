"""Tests for pull_optionmetrics: its SQL, and the files and resuming of pull_all.

All but the last test run offline. As in HW3's ``test_pull_optionmetrics.py``,
the SQL runs against a small in-memory SQLite database laid out like
``optionm_all.opprcd{YYYY}``. SQLite cannot subtract dates, so the fake
connection swaps the Postgres days-to-expiry expression for SQLite's
``julianday`` equivalent; the rest of the SQL runs as written. The rows are
synthetic.
"""

import importlib.util
import itertools
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

import pull_optionmetrics as pom

SPX, DJX = pom.INDEXES["SPX"], pom.INDEXES["DJX"]
SQLITE_DAYS = "CAST(julianday(exdate) - julianday(date) AS INTEGER)"
_optionids = itertools.count(1)


def _row(date, days, secid=SPX, cp_flag="C"):
    """One synthetic quote. secid and optionid are floats, as WRDS returns them."""
    exdate = (pd.Timestamp(date) + pd.Timedelta(days=days)).strftime("%Y-%m-%d")
    values = {
        "secid": float(secid),
        "date": date,
        "exdate": exdate,
        "cp_flag": cp_flag,
        "strike_price": 4_000_000.0,
        "best_bid": 10.0,
        "best_offer": 10.5,
        "volume": 5.0,
        "open_interest": 100.0,
        "optionid": float(next(_optionids)),
        "symbol": "SPX 240119C4000000",
        "am_settlement": 1,
        "ss_flag": "0",
        "expiry_indicator": None,
    }
    return tuple(values[c] for c in pom.COLUMNS)


class FakeWRDS:
    """Stands in for ``wrds.Connection``: ``raw_sql`` runs on in-memory SQLite."""

    def __init__(self, rows, table_years):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("ATTACH DATABASE ':memory:' AS optionm_all")
        placeholders = ", ".join("?" * len(pom.COLUMNS))
        for year in table_years:
            table = f"optionm_all.opprcd{year}"
            self.conn.execute(f"CREATE TABLE {table} ({', '.join(pom.COLUMNS)})")
            in_year = [r for r in rows if r[1].startswith(str(year))]
            self.conn.executemany(
                f"INSERT INTO {table} VALUES ({placeholders})", in_year
            )
        self.queries = []

    def raw_sql(self, sql, date_cols=None, return_iter=False):
        self.queries.append(sql)
        sql = sql.replace(pom.DAYS_TO_EXPIRY_SQL, SQLITE_DAYS)
        # Chunks of 2 rows, so that pull_all's concatenation is exercised.
        chunksize = 2 if return_iter else None
        return pd.read_sql_query(
            sql, self.conn, parse_dates=date_cols, chunksize=chunksize
        )

    def close(self):
        pass  # keep the database open across calls to pull_all within a test


def _run(fake, query):
    return fake.raw_sql(query, date_cols=pom.DATE_COLS)


def test_query_keeps_the_index_and_the_maturity_window():
    fake = FakeWRDS(
        [
            _row("2024-03-01", pom.MIN_DAYS_SQL - 1),  # too short: drop
            _row("2024-03-01", pom.MIN_DAYS_SQL),  # boundary: keep
            _row("2024-03-01", 100),  # keep
            _row("2024-03-01", pom.MAX_DAYS_SQL),  # boundary: keep
            _row("2024-03-01", pom.MAX_DAYS_SQL + 1),  # too long: drop
            _row("2024-03-01", 100, secid=DJX),  # the other index: drop
        ],
        table_years=[2024],
    )
    result = _run(fake, pom.build_opprcd_query(SPX, 2024, "2004-01-01", "2025-08-29"))
    days = sorted((result["exdate"] - result["date"]).dt.days)
    assert days == [pom.MIN_DAYS_SQL, 100, pom.MAX_DAYS_SQL]
    assert set(result["secid"]) == {SPX}
    assert list(result.columns) == list(pom.COLUMNS)


def test_query_clips_the_dates_to_the_sample_and_the_year():
    assert pom._year_window(2004, "2004-03-01", "2025-08-29") == (
        "2004-03-01",
        "2004-12-31",
    )
    assert pom._year_window(2025, "2004-01-01", "2025-08-29") == (
        "2025-01-01",
        "2025-08-29",
    )
    fake = FakeWRDS(
        [_row("2025-08-29", 100), _row("2025-09-02", 100)],  # last day; after the end
        table_years=[2025],
    )
    result = _run(fake, pom.build_opprcd_query(SPX, 2025, "2004-01-01", "2025-08-29"))
    assert list(result["date"]) == [pd.Timestamp("2025-08-29")]


def test_count_query_counts_every_maturity():
    fake = FakeWRDS(
        [_row("2024-03-01", d) for d in (1, 100, 3000)]
        + [_row("2024-03-01", 100, DJX)],
        table_years=[2024],
    )
    count = fake.raw_sql(
        pom.build_universe_count_query(SPX, 2024, "2004-01-01", "2025-08-29")
    )
    assert int(count["n_rows"].iloc[0]) == 3


def test_postgres_sql_filters_by_secid_and_days_to_expiry():
    query = pom.build_opprcd_query(SPX, 2024, "2004-01-01", "2025-08-29")
    assert "FROM optionm_all.opprcd2024" in query
    assert f"secid = {SPX}" in query
    assert "date BETWEEN '2024-01-01' AND '2024-12-31'" in query
    window = f"(exdate - date) BETWEEN {pom.MIN_DAYS_SQL} AND {pom.MAX_DAYS_SQL}"
    assert window in query


def _two_year_fake():
    rows = [
        _row(date, days, secid)
        for date in ("2023-06-01", "2023-12-29", "2024-01-02", "2024-03-28")
        for days in (5, 60, 400)  # 5 days: in the universe count, not in the pull
        for secid in (SPX, DJX)
    ]
    return FakeWRDS(rows, table_years=[2023, 2024])


def test_pull_all_writes_each_index_year_with_its_metadata(tmp_path):
    fake = _two_year_fake()
    written = pom.pull_all(
        "2023-01-01", "2024-12-31", data_dir=tmp_path, connect=lambda: fake
    )
    expected = {
        pom.raw_path(i, y, tmp_path) for i in ("SPX", "DJX") for y in (2023, 2024)
    }
    assert set(written) == expected
    df = pd.read_parquet(pom.raw_path("SPX", 2024, tmp_path))
    assert len(df) == 4  # 2 dates x the 60- and 400-day quotes
    assert df["secid"].dtype == "int64" and set(df["secid"]) == {SPX}
    assert df["optionid"].dtype == "int64"
    metadata = pom.read_pull_metadata(pom.raw_path("SPX", 2024, tmp_path))
    assert metadata["rows_universe"] == 6  # the 5-day quotes count too
    assert metadata["query"] == pom.build_opprcd_query(
        SPX, 2024, "2023-01-01", "2024-12-31"
    )


def test_pull_all_skips_current_files_without_connecting(tmp_path):
    fake = _two_year_fake()
    pom.pull_all("2023-01-01", "2024-12-31", data_dir=tmp_path, connect=lambda: fake)

    def no_connection():
        pytest.fail("pull_all connected to WRDS although every file was current")

    assert (
        pom.pull_all(
            "2023-01-01", "2024-12-31", data_dir=tmp_path, connect=no_connection
        )
        == []
    )


def test_a_new_end_date_repulls_only_the_last_year(tmp_path):
    fake = _two_year_fake()
    pom.pull_all("2023-01-01", "2024-12-31", data_dir=tmp_path, connect=lambda: fake)
    fake.queries.clear()
    written = pom.pull_all(
        "2023-01-01", "2024-02-29", data_dir=tmp_path, connect=lambda: fake
    )
    assert set(written) == {pom.raw_path(i, 2024, tmp_path) for i in ("SPX", "DJX")}
    assert all("opprcd2024" in q for q in fake.queries)
    assert len(pd.read_parquet(pom.raw_path("SPX", 2024, tmp_path))) == 2  # Jan 2 only


def test_a_file_without_metadata_is_pulled_again(tmp_path):
    fake = _two_year_fake()
    pom.pull_all("2024-01-01", "2024-12-31", data_dir=tmp_path, connect=lambda: fake)
    path = pom.raw_path("DJX", 2024, tmp_path)
    pd.DataFrame({"x": [1]}).to_parquet(path)  # e.g. written by an older version
    path.with_name("other.parquet").write_bytes(b"not parquet")
    assert pom.read_pull_metadata(path.with_name("other.parquet")) is None
    written = pom.pull_all(
        "2024-01-01", "2024-12-31", data_dir=tmp_path, connect=lambda: fake
    )
    assert written == [path]


def test_an_empty_result_stops_the_pull(tmp_path):
    fake = FakeWRDS([_row("2024-03-01", 100, SPX)], table_years=[2024])  # no DJX rows
    with pytest.raises(RuntimeError, match="No DJX rows"):
        pom.pull_all(
            "2024-01-01", "2024-12-31", data_dir=tmp_path, connect=lambda: fake
        )
    assert pom.is_current(
        pom.raw_path("SPX", 2024, tmp_path),
        pom.build_opprcd_query(SPX, 2024, "2024-01-01", "2024-12-31"),
    )  # the file written before the error is kept


def test_output_paths_match_the_doit_targets():
    spec = importlib.util.spec_from_file_location(
        "dodo", Path(__file__).resolve().parents[1] / "dodo.py"
    )
    dodo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dodo)
    ours = {pom.raw_path(i, y) for i in pom.INDEXES for y in pom.years()}
    assert ours == set(dodo.OPPRCD)
    assert "pull_optionmetrics" in dodo.DOIT_CONFIG["default_tasks"]


@pytest.mark.wrds
def test_live_query_returns_one_day_of_spx():
    """One trading day of SPX quotes from WRDS. Sends one Duo push."""
    db = pom._connect()
    try:
        query = pom.build_opprcd_query(SPX, 2020, "2020-01-02", "2020-01-02")
        df = db.raw_sql(query, date_cols=pom.DATE_COLS)
    finally:
        db.close()
    assert len(df) > 0
    assert list(df.columns) == list(pom.COLUMNS)
    assert set(df["secid"].astype(int)) == {SPX}
    days = (df["exdate"] - df["date"]).dt.days
    assert days.between(pom.MIN_DAYS_SQL, pom.MAX_DAYS_SQL).all()
