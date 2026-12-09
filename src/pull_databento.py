"""Pull CME futures from Databento: daily bars, and fed funds trades around FOMC news.

Domain C (Treasuries and monetary policy). Stage: pull. This is the shared
Databento module: domain B uses its daily bars.

What it pulls
-------------
From ``DATABENTO_DATASET`` (CME Globex), all free under the course subscription:

- daily bars for ``ZQ`` (fed funds), ``SR1`` and ``SR3`` (SOFR) and ``GE``
  (Eurodollar, to 2023), for the futures-implied rates in ``calc_benchmarks``;
- every ``ZQ`` trade within ``FOMC_WINDOW_MINUTES`` of each announcement in
  ``data_manual/fomc_announcements.csv``, for ``calc_fomc_surprises``.

Outputs
-------
- ``DATA_DIR/futures_daily.parquet``: the daily bars, one row per outright
  contract per trading day. Columns: ``date`` (the trading date, tz-naive),
  ``parent`` (``ZQ``, ``SR1``, ``SR3`` or ``GE``), ``symbol`` (the contract, such
  as ``ZQU6``), ``open``, ``high``, ``low``, ``close``, ``volume``. Prices are in
  index points: the implied rate in percent is ``100 - price``. A bar's close is
  the last trade of the day, not the settlement price, so it can be stale for
  thinly traded deferred contracts.
- ``DATA_DIR/zq_event_trades.parquet``: ``event_id, ts_utc, ts_et, symbol,
  price, size``, for the announcement windows only.

Why only ``ohlcv-1d`` for the daily bars: the ``statistics`` schema (settlement
prices) has about 84 million records for these four families and ``definition``
about 50 million, against 2 million for ``ohlcv-1d``. All three are free, but
the daily bars are what ``calc_benchmarks`` needs. The contract month is not
stored: the symbol holds it (``ZQU6`` is September), and its single year digit
is resolved against the bar's date by whoever uses it.

Rules
-----
- Every request goes through ``assert_query_is_free``, unchanged. It calls
  ``get_cost`` first and refuses anything above $0.00.
- Pull intraday data only for event windows, never whole histories.
- Databento timestamps are UTC, and FOMC times are US Eastern. Convert with
  ``America/New_York``, and test across a daylight-saving change.
- CME data starts on 2010-06-06; earlier surprises need Bloomberg. The requested
  dates are clamped to what the dataset has.
- The parent symbols (``ZQ.FUT`` and so on) also return calendar spreads, such
  as ``ZQU6-ZQZ6``: keep only outright contracts.

Reuse: HW2 ``src/pull_fed_funds_futures.py`` (``assert_query_is_free``, copied
unchanged) and ``src/fedwatch.py`` (the outright-contract pattern).
"""

import re
from pathlib import Path

import pandas as pd

from settings import DATABENTO_DATASET, END_DATE, START_DATE, config

DATA_DIR = config("DATA_DIR")
# cast=str: settings.config() passes cast=None through to decouple otherwise,
# and then fails when there is no .env (as in CI).
DATABENTO_API_KEY = config("DATABENTO_API_KEY", default="", cast=str)

STYPE_IN = "parent"  # a parent symbol such as ZQ.FUT expands to every contract
DAILY_SCHEMA = "ohlcv-1d"  # one open-high-low-close-volume bar per trading day
DAILY_FILE = "futures_daily.parquet"

## The four contract families, as Databento parent symbols.
PARENTS = {
    "ZQ": "ZQ.FUT",  # 30-day fed funds
    "SR1": "SR1.FUT",  # 1-month SOFR
    "SR3": "SR3.FUT",  # 3-month SOFR
    "GE": "GE.FUT",  # Eurodollar (3-month LIBOR), to 2023
}

## CME futures month codes. An outright contract is its family plus a month code
## and one year digit, e.g. "ZQU6". Calendar spreads, such as "ZQU6-ZQZ6", do
## not match.
MONTH_CODES = "FGHJKMNQUVXZ"
OUTRIGHT = {parent: re.compile(rf"^{parent}[{MONTH_CODES}]\d$") for parent in PARENTS}


def build_query(schema, start_date, end_date, parents=PARENTS):
    """The one dict that feeds both ``get_cost`` and ``get_range``.

    The cost guard therefore always prices exactly the query that is pulled.
    ``end_date`` is exclusive, as in Databento.
    """
    return dict(
        dataset=DATABENTO_DATASET,
        symbols=list(parents.values()),
        stype_in=STYPE_IN,
        schema=schema,
        start=start_date,
        end=end_date,
    )


def _naive_utc(value):
    """A Databento timestamp string as a tz-naive UTC ``Timestamp``."""
    ts = pd.Timestamp(value)
    if ts.tzinfo is not None:
        ts = ts.tz_convert("UTC").tz_localize(None)
    return ts


def clamp_dates(client, start_date=START_DATE, end_date=END_DATE):
    """The query's ``(start, end)`` as ``YYYY-MM-DD`` strings, inside the dataset.

    ``start_date`` and ``end_date`` are the sample's first and last day, both
    inclusive. Databento's ``end`` is exclusive, so the query ends the day
    after ``end_date``. Both ends are clamped to the dataset's available range:
    the CME data starts on 2010-06-06, and recent data lags real time by about
    a day. Asking outside the range raises, so we clamp instead.
    """
    available = client.metadata.get_dataset_range(DATABENTO_DATASET)
    first = _naive_utc(available["start"]).normalize()
    last = _naive_utc(available["end"])
    start = max(pd.Timestamp(start_date), first)
    end = min(pd.Timestamp(end_date) + pd.Timedelta(days=1), last)
    if start >= end:
        raise ValueError(f"No data to pull: {start:%Y-%m-%d} to {end:%Y-%m-%d}")
    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")


def assert_query_is_free(cost):
    """Abort (SystemExit) unless Databento's estimate for the query is $0.00.

    DO NOT MODIFY OR BYPASS THIS GUARD. Everything this project pulls is
    covered by the course's CME Globex subscription, so the estimate should
    always be $0.00. If it is not -- the query was edited, or the API key
    belongs to an account without the subscription -- we stop before
    downloading anything, so no run of this script ever spends money.
    """
    print(f"Databento cost estimate for this query: ${cost:,.2f}")
    if cost > 0:
        print(
            f"\nABORTING: the estimate is ${cost:,.4f}, but everything this "
            "project pulls should be free ($0.00) under the course's Databento "
            "subscription. Nothing was downloaded and nothing was charged.\n"
            "Check that your API key belongs to an account covered by the "
            "course subscription and that the query (dataset, schema, symbols, "
            "dates) has not been modified."
        )
        raise SystemExit(1)


def parent_of(symbol):
    """The family (``ZQ``, ``SR1``, ``SR3`` or ``GE``) of an outright symbol, else None.

    Calendar spreads and any other symbol give None.
    """
    for parent, pattern in OUTRIGHT.items():
        if pattern.match(symbol):
            return parent
    return None


def tidy_daily_bars(bars):
    """Daily bars from ``get_range(...).to_df().reset_index()``, outrights only.

    Adds ``parent`` and ``date`` (the trading date: ohlcv-1d bars are stamped
    00:00 UTC of the trading date), drops every symbol that is not an outright
    contract of one of the four families, and prints how many rows that was.
    Raises if a contract has two bars on the same date.
    """
    out = bars.copy()
    out["parent"] = out["symbol"].map(parent_of)
    kept = out["parent"].notna()
    dropped = sorted(set(out.loc[~kept, "symbol"]))
    print(
        f"Databento bars: {len(out):,} rows -> {kept.sum():,} outright "
        f"(dropped {(~kept).sum():,} rows of {len(dropped)} spread symbols, "
        f"e.g. {dropped[:3]})"
    )
    out = out[kept].copy()
    utc = out["ts_event"].dt.tz_convert("UTC")
    out["date"] = utc.dt.normalize().dt.tz_localize(None)
    columns = ["date", "parent", "symbol", "open", "high", "low", "close", "volume"]
    out = out[columns].sort_values(["parent", "symbol", "date"]).reset_index(drop=True)
    if out.duplicated(["symbol", "date"]).any():
        raise ValueError("Two daily bars for the same symbol and date")
    return out


def pull_futures_daily(start_date=START_DATE, end_date=END_DATE):
    """Pull the daily bars of every outright ZQ, SR1, SR3 and GE contract.

    Free, and checked: ``get_cost`` prices the exact query first, and
    ``assert_query_is_free`` stops the pull unless the estimate is $0.00.
    """
    import databento as db

    client = db.Historical(key=DATABENTO_API_KEY)
    start, end = clamp_dates(client, start_date, end_date)
    query = build_query(DAILY_SCHEMA, start, end)
    assert_query_is_free(client.metadata.get_cost(**query))
    bars = client.timeseries.get_range(**query).to_df().reset_index()
    return tidy_daily_bars(bars)


def load_futures_daily(data_dir=DATA_DIR):
    """Load ``futures_daily.parquet`` from ``data_dir``."""
    return pd.read_parquet(Path(data_dir) / DAILY_FILE)


if __name__ == "__main__":
    if not DATABENTO_API_KEY:
        raise SystemExit(
            "DATABENTO_API_KEY is empty: set it in .env (see .env.example)."
        )
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    daily = pull_futures_daily()
    daily.to_parquet(DATA_DIR / DAILY_FILE, index=False)
    print(
        f"Saved {len(daily):,} rows for {daily['symbol'].nunique()} contracts "
        f"({daily['date'].min():%Y-%m-%d} to {daily['date'].max():%Y-%m-%d}) "
        f"to {DATA_DIR / DAILY_FILE}"
    )