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
  contract per day. Columns: ``date``, ``parent`` (``ZQ``, ``SR1``, ``SR3`` or
  ``GE``), ``symbol`` (such as ``ZQU6``), ``contract_month`` (the first day of
  the contract's month), ``open``, ``high``, ``low``, ``close``, ``volume``.
  Prices are in index points: the implied rate in percent is ``100 - price``.
- ``date`` is a UTC calendar day, not a CME trading day: a bar covers 00:00 to
  24:00 UTC, which is 8 pm ET to 8 pm ET (7 pm in winter). So ``close`` is the
  last trade before 8 pm ET (7 pm in winter), not the settlement price, and it
  can be stale for thinly traded deferred contracts. A Sunday bar holds only the
  first two hours of the Monday session (Globex opens at 6 pm ET on Sunday); a
  Monday to Friday bar holds the full US day, including the FOMC announcement.
- ``contract_month`` is needed because a symbol has one year digit, so it is
  reused every ten years: ``ZQF1`` is January 2011 in 2010 and January 2021 in
  2019. ``contract_month`` resolves it from the bar's date. Do not group by
  ``symbol`` alone across years.
- ``DATA_DIR/zq_event_trades.parquet``: ``event_id, ts_utc, ts_et, symbol,
  price, size``, for the announcement windows only. ``event_id`` is the
  announcement's date (``YYYY-MM-DD``, as in the calendar), ``ts_utc`` and
  ``ts_et`` are the same instant in UTC and in US Eastern, and only outright
  ``ZQ`` contracts are kept. A window runs ``FOMC_WINDOW_MINUTES`` either side
  of the announcement. Only the announcements from 2010-06-06 on can have
  trades. The Sunday 2020-03-15 announcement (5 pm ET) comes before Globex
  reopens at 6 pm ET, so its window has trades only after the announcement.

Why only ``ohlcv-1d`` for the daily bars: the ``statistics`` schema (settlement
prices) has about 84 million records for these four families and ``definition``
about 50 million, against 2 million for ``ohlcv-1d``. All three are free, but
the daily bars are what ``calc_benchmarks`` needs.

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

from settings import (
    DATABENTO_DATASET,
    END_DATE,
    FOMC_WINDOW_MINUTES,
    START_DATE,
    config,
)

DATA_DIR = config("DATA_DIR")
MANUAL_DATA_DIR = config("MANUAL_DATA_DIR")
# cast=str: settings.config() passes cast=None through to decouple otherwise,
# and then fails when there is no .env (as in CI).
DATABENTO_API_KEY = config("DATABENTO_API_KEY", default="", cast=str)

STYPE_IN = "parent"  # a parent symbol such as ZQ.FUT expands to every contract
DAILY_SCHEMA = "ohlcv-1d"  # one open-high-low-close-volume bar per trading day
DAILY_FILE = "futures_daily.parquet"
EVENT_TRADES_FILE = "zq_event_trades.parquet"
CALENDAR_FILE = "fomc_announcements.csv"
TRADES_SCHEMA = "trades"  # every trade, for the event windows only
EASTERN = "America/New_York"
# One window of ZQ trades is a few thousand records. The limit was set before the
# first pull, so a request above it is a wrong query, not data.
MAX_EVENT_RECORDS = 500_000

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
MONTH_NUMBER = {code: n for n, code in enumerate(MONTH_CODES, start=1)}
## How many months after its contract month a contract still trades. SR3's
## reference quarter is the three months from its contract month.
MONTHS_TRADED_AFTER = {"ZQ": 0, "SR1": 0, "SR3": 3, "GE": 0}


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


def last_trading_day(year, month):
    """Two days before the third Wednesday: the last day a GE contract trades."""
    first = pd.Timestamp(year=year, month=month, day=1)
    offset = (2 - first.weekday()) % 7 + 14
    return first + pd.Timedelta(days=offset) - pd.Timedelta(days=2)


def contract_month(symbol, bar_date):
    """First day of the contract month of an outright ``symbol`` traded on ``bar_date``.

    A symbol has one year digit, so it is reused every ten years: ``ZQF1`` is
    January 2011 in 2010 and January 2021 in 2019. A contract trades until
    ``MONTHS_TRADED_AFTER`` months after its contract month (none for ``ZQ``,
    ``SR1`` and ``GE``; three for ``SR3``, whose reference quarter starts in the
    contract month), so its month is the first one with that month code and year
    digit that the bar is not too late for.
    """
    parent = parent_of(symbol)
    if parent is None:
        raise ValueError(f"Not an outright contract symbol: {symbol!r}")
    month = MONTH_NUMBER[symbol[len(parent)]]
    bar = pd.Timestamp(bar_date) - pd.DateOffset(months=MONTHS_TRADED_AFTER[parent])
    year = bar.year + (int(symbol[-1]) - bar.year) % 10
    if (year, month) < (bar.year, bar.month):
        year += 10
    elif parent == "GE" and bar > last_trading_day(year, month):
        # The symbol is reused ten years on: later bars belong to the successor.
        year += 10
    return pd.Timestamp(year=year, month=month, day=1)


def tidy_daily_bars(bars):
    """Daily bars from ``get_range(...).to_df().reset_index()``, outrights only.

    Adds ``parent``, ``date`` (the UTC day: ohlcv-1d bars are stamped 00:00 UTC
    of their day) and ``contract_month``, drops every symbol that is not an outright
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
    months = [contract_month(s, d) for s, d in zip(out["symbol"], out["date"])]
    out["contract_month"] = pd.to_datetime(months)
    columns = [
        "date", "parent", "symbol", "contract_month",
        "open", "high", "low", "close", "volume",
    ]  # fmt: skip
    out = out[columns].sort_values(["parent", "contract_month", "date"])
    out = out.reset_index(drop=True)
    if out.duplicated(["parent", "contract_month", "date"]).any():
        raise ValueError("Two daily bars for the same contract and date")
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


def announcement_utc(date, time_et):
    """The announcement as a UTC ``Timestamp``.

    ``time_et`` is the US Eastern clock time on ``date`` (EST or EDT, as in
    force that day), as in ``fomc_announcements.csv``.
    """
    return pd.Timestamp(f"{date} {time_et}").tz_localize(EASTERN).tz_convert("UTC")


def load_events(path=None, window_minutes=FOMC_WINDOW_MINUTES):
    """Every announcement in the calendar, with its request window in UTC.

    Columns: ``event_id`` (the announcement date, ``YYYY-MM-DD``),
    ``announce_utc``, and the window ``start`` and ``end``, which are
    ``window_minutes`` before and after the announcement.
    """
    path = Path(path) if path else MANUAL_DATA_DIR / CALENDAR_FILE
    calendar = pd.read_csv(path, dtype={"date": str, "time_et": str})
    announce = [
        announcement_utc(d, t) for d, t in zip(calendar["date"], calendar["time_et"])
    ]
    events = pd.DataFrame({"event_id": calendar["date"], "announce_utc": announce})
    window = pd.Timedelta(minutes=window_minutes)
    events["start"] = events["announce_utc"] - window
    events["end"] = events["announce_utc"] + window
    return events


def select_events(events, first, last):
    """The events whose whole window lies inside ``[first, last]`` (UTC dates).

    The CME data starts on 2010-06-06, so the earlier announcements need
    Bloomberg and are left out here.
    """
    first, last = pd.Timestamp(first, tz="UTC"), pd.Timestamp(last, tz="UTC")
    keep = (events["start"] >= first) & (events["end"] <= last)
    print(f"FOMC events: {len(events)} in the calendar, {keep.sum()} inside the data")
    return events[keep].reset_index(drop=True)


def window_query(event):
    """The ``trades`` query for one event: the same dict for cost, count and pull.

    ``start`` and ``end`` are UTC timestamps without a zone, which Databento
    reads as UTC. ``end`` is exclusive.
    """
    fmt = "%Y-%m-%dT%H:%M:%S"
    return build_query(
        TRADES_SCHEMA,
        event["start"].strftime(fmt),
        event["end"].strftime(fmt),
        parents={"ZQ": PARENTS["ZQ"]},
    )


def assert_window_is_small(n_records, event_id, limit=MAX_EVENT_RECORDS):
    """Abort if one event's window holds more than ``limit`` trades.

    The limit was set before the first pull. A window of a few hours of ZQ
    trades is far below it, so exceeding it means the query is wrong.
    """
    if n_records > limit:
        raise SystemExit(
            f"ABORTING: the window of {event_id} holds {n_records:,} records, "
            f"above the limit of {limit:,}. Nothing was downloaded."
        )


def tidy_event_trades(trades, event_id):
    """One event's trades from ``get_range(...).to_df().reset_index()``.

    Keeps the outright ``ZQ`` contracts (the parent also returns calendar
    spreads) and adds ``event_id``, ``ts_utc`` and ``ts_et``, the same instant
    in US Eastern time. Sorted by time.
    """
    columns = ["event_id", "ts_utc", "ts_et", "symbol", "price", "size"]
    if trades.empty:
        return pd.DataFrame(columns=columns)
    out = trades[trades["symbol"].map(parent_of) == "ZQ"].copy()
    out["ts_utc"] = out["ts_event"].dt.tz_convert("UTC")
    out["ts_et"] = out["ts_utc"].dt.tz_convert(EASTERN)
    out["event_id"] = event_id
    out = out[columns].sort_values("ts_utc", kind="stable")
    return out.reset_index(drop=True)


def pull_zq_event_trades(start_date=START_DATE, end_date=END_DATE):
    """Pull every ``ZQ`` trade within the window of each FOMC announcement.

    One request per event, each priced with ``get_cost`` and sized with
    ``get_record_count`` first, and stopped unless the cost is $0.00 and the
    window is small.
    """
    import databento as db

    client = db.Historical(key=DATABENTO_API_KEY)
    first, last = clamp_dates(client, start_date, end_date)
    events = select_events(load_events(), first, last)
    frames = []
    for _, event in events.iterrows():
        query = window_query(event)
        assert_query_is_free(client.metadata.get_cost(**query))
        n_records = client.metadata.get_record_count(**query)
        assert_window_is_small(n_records, event["event_id"])
        trades = client.timeseries.get_range(**query).to_df().reset_index()
        frames.append(tidy_event_trades(trades, event["event_id"]))
    out = pd.concat(frames, ignore_index=True)
    empty = sorted(set(events["event_id"]) - set(out["event_id"]))
    print(f"Event trades: {len(out):,} trades in {events.shape[0]} windows")
    print(f"Windows with no ZQ trade at all: {empty}")
    return out


def load_event_trades(data_dir=DATA_DIR):
    """Load ``zq_event_trades.parquet`` from ``data_dir``."""
    return pd.read_parquet(Path(data_dir) / EVENT_TRADES_FILE)


if __name__ == "__main__":
    if not DATABENTO_API_KEY:
        raise SystemExit(
            "DATABENTO_API_KEY is empty: set it in .env (see .env.example)."
        )
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    daily = pull_futures_daily()
    daily.to_parquet(DATA_DIR / DAILY_FILE, index=False)
    n_contracts = daily.groupby(["parent", "contract_month"]).ngroups
    print(
        f"Saved {len(daily):,} rows for {n_contracts} contracts "
        f"({daily['date'].min():%Y-%m-%d} to {daily['date'].max():%Y-%m-%d}) "
        f"to {DATA_DIR / DAILY_FILE}"
    )
    event_trades = pull_zq_event_trades()
    event_trades.to_parquet(DATA_DIR / EVENT_TRADES_FILE, index=False)
    print(f"Saved {len(event_trades):,} trades to {DATA_DIR / EVENT_TRADES_FILE}")
