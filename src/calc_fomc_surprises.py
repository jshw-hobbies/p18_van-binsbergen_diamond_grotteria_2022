"""Monetary policy surprises for every FOMC announcement, from fed funds futures.

Domain C (Treasuries and monetary policy). Stage: calc.

Inputs
------
- ``data_manual/fomc_announcements.csv``: the hand-built calendar, with times in
  US Eastern, including unscheduled meetings.
- ``DATA_DIR/zq_event_trades.parquet`` (from ``pull_databento``), from 2010-06.
- ``DATA_DIR/futures_daily.parquet`` (from ``pull_databento``): the daily bars,
  used for the daily version and for events that have no usable intraday trades.
- Optional: ``DATA_DIR/manual/bloomberg_ff.csv`` with the columns ``date, FF1,
  FF2``: the daily closes of the Bloomberg ``FF1`` and ``FF2 Comdty`` series (the
  first and second fed funds futures, as prices), for 2004 to 2010-05. If it is
  missing, a message is printed and the earlier events are left out. Raw Bloomberg
  data never goes into git. Adjust ``load_bloomberg`` if the lab's export differs.

Outputs
-------
- ``DATA_DIR/fomc_surprises.parquet``. Grain: one row per event. Columns:
  ``date, time_et, scheduled, surprise, contract_used, method, source``, with
  ``method`` in {intraday, daily} and ``source`` in {databento, bloomberg}.
  ``surprise`` is in percentage points: +0.05 is a surprise rate rise of 5 bp.
- ``DATA_DIR/fomc_surprises_overlap.parquet``: the events that have both an
  intraday and a daily Databento surprise, for the validation exhibit: ``date,
  surprise_intraday, surprise_daily, contract_used``.

Surprise
--------
Let f = 100 - the futures price, d = the announcement's day of the month and D =
the number of days in the month. The surprise is the change in f of the
current-month contract, scaled by D / (D - d) (Kuttner's 2001 scaling, because
the contract averages the rate over the whole month). If the announcement falls
in the last 7 days of the month (D - d < 7), the next-month contract is used
instead, unscaled: that is the rule in this module's spec.

The change is measured:

- intraday (Databento, 2010-06 on): from the last trade at least 10 minutes
  before the announcement to the first trade at least 20 minutes after, in the
  same contract;
- daily: close to close on the announcement day, from the previous bar to the
  announcement day's bar. Databento's daily bars are UTC days, so the announcement
  day's bar runs to 8 pm ET (7 pm in winter). Bloomberg's ``FF1`` is the current
  month and ``FF2`` the next.
  These are generic series that roll to the next contract at the month end, so for
  an announcement on the first trading day of a month the previous bar of ``FF1``
  is still last month's contract and the change mixes two contracts. This path
  does not correct for that; it matters only if the Bloomberg export exists.

Each event uses the intraday value if it has one, else the daily Databento value,
else the Bloomberg value for the events before 2010-06. An event with none is left
out and printed. The Sunday 2020-03-15 announcement, made before Globex reopens,
has no trade before it, so it gets the daily value.

Feeds Table 9, whose daily adaptation needs the professor's OK.

Reuse: HW2 ``src/fedwatch.py`` for the idea of reading a rate change out of the
month's contract with the weight D / (D - d). The 7-day rule is new.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from pull_databento import CALENDAR_FILE, announcement_utc, contract_month
from settings import config

DATA_DIR = config("DATA_DIR")
MANUAL_DATA_DIR = config("MANUAL_DATA_DIR")

OUTPUT_FILE = "fomc_surprises.parquet"
OVERLAP_FILE = "fomc_surprises_overlap.parquet"
BLOOMBERG_FILE = "bloomberg_ff.csv"
COLUMNS = [
    "date",
    "time_et",
    "scheduled",
    "surprise",
    "contract_used",
    "method",
    "source",
]

MINUTES_BEFORE = 10  # the last trade at least this long before the announcement
MINUTES_AFTER = 20  # the first trade at least this long after it
LAST_DAYS = 7  # in the last 7 days of a month, use the next month's contract
DATABENTO_START = pd.Timestamp("2010-06-06")  # CME data starts here


def load_calendar(path=None):
    """The FOMC calendar with each announcement as a UTC ``Timestamp``."""
    path = Path(path) if path else MANUAL_DATA_DIR / CALENDAR_FILE
    calendar = pd.read_csv(path, dtype={"date": str, "time_et": str})
    calendar["scheduled"] = calendar["scheduled"].astype(str).str.lower().eq("true")
    times = zip(calendar["date"], calendar["time_et"])
    calendar["announce_utc"] = [announcement_utc(d, t) for d, t in times]
    return calendar


def target_contract(date):
    """The contract month to use and the scale, for an announcement on ``date``.

    Returns ``(month, scale)``. ``month`` is the first day of the contract month:
    the announcement's own month, scaled by ``D / (D - d)``, or, in the last 7
    days of the month, the next month, unscaled.
    """
    day = pd.Timestamp(date)
    remaining = day.days_in_month - day.day
    first = day.replace(day=1)
    if remaining < LAST_DAYS:
        return first + pd.offsets.MonthBegin(1), 1.0
    return first, day.days_in_month / remaining


def intraday_surprise(trades, date, announce_utc, month, scale):
    """The intraday surprise of one event, and the contract it used.

    ``trades`` are the event's ``zq_event_trades`` rows. The change in ``100 -
    price`` runs from the last trade at least ``MINUTES_BEFORE`` before the
    announcement to the first trade at least ``MINUTES_AFTER`` after it, in the
    contract of ``month``. NaN if either side has no trade.
    """
    symbols = [s for s in trades["symbol"].unique() if contract_month(s, date) == month]
    if not symbols:
        return np.nan, None
    contract = trades[trades["symbol"] == symbols[0]].sort_values(
        "ts_utc", kind="stable"
    )
    before = contract[
        contract["ts_utc"] <= announce_utc - pd.Timedelta(minutes=MINUTES_BEFORE)
    ]
    after = contract[
        contract["ts_utc"] >= announce_utc + pd.Timedelta(minutes=MINUTES_AFTER)
    ]
    if before.empty or after.empty:
        return np.nan, symbols[0]
    change = (100 - after["price"].iloc[0]) - (100 - before["price"].iloc[-1])
    return scale * change, symbols[0]


def daily_surprise(bars, date, month, scale):
    """The daily surprise from ``futures_daily``: the previous bar to the day's bar.

    Uses the ``ZQ`` contract of ``month``. NaN if either bar is missing.
    """
    day = pd.Timestamp(date)
    contract = bars[(bars["parent"] == "ZQ") & (bars["contract_month"] == month)]
    contract = contract.sort_values("date")
    today = contract[contract["date"] == day]
    previous = contract[contract["date"] < day]
    if today.empty or previous.empty:
        return np.nan, None
    change = (100 - today["close"].iloc[0]) - (100 - previous["close"].iloc[-1])
    return scale * change, today["symbol"].iloc[0]


def load_bloomberg(path=None):
    """The optional Bloomberg ``FF1`` / ``FF2`` daily closes, or None."""
    path = Path(path) if path else DATA_DIR / "manual" / BLOOMBERG_FILE
    if not path.exists():
        print(f"no {path}: the events before 2010-06 are left out")
        return None
    return (
        pd.read_csv(path, parse_dates=["date"])
        .sort_values("date")
        .reset_index(drop=True)
    )


def bloomberg_surprise(ff, date, month, scale):
    """The daily surprise from Bloomberg (``FF1`` same month, ``FF2`` next)."""
    day = pd.Timestamp(date)
    column = "FF1" if month == day.replace(day=1) else "FF2"
    today = ff[ff["date"] == day]
    previous = ff[ff["date"] < day]
    if today.empty or previous.empty or np.isnan(today[column].iloc[0]):
        return np.nan, None
    change = (100 - today[column].iloc[0]) - (100 - previous[column].iloc[-1])
    return scale * change, column


def build_surprises(calendar, trades, daily, bloomberg=None):
    """One row per event with a surprise, and the dates of the events with none."""
    rows, skipped = [], []
    for event in calendar.itertuples():
        month, scale = target_contract(event.date)
        value, contract, method, source = np.nan, None, None, None
        mine = trades[trades["event_id"] == event.date] if trades is not None else None
        if mine is not None and not mine.empty:
            args = (mine, event.date, event.announce_utc, month, scale)
            value, contract = intraday_surprise(*args)
            method, source = "intraday", "databento"
        if np.isnan(value) and daily is not None:
            value, contract = daily_surprise(daily, event.date, month, scale)
            method, source = "daily", "databento"
        if np.isnan(value) and bloomberg is not None:
            value, contract = bloomberg_surprise(bloomberg, event.date, month, scale)
            method, source = "daily", "bloomberg"
        if np.isnan(value):
            skipped.append(event.date)
            continue
        row = [
            event.date,
            event.time_et,
            event.scheduled,
            value,
            contract,
            method,
            source,
        ]
        rows.append(row)
    out = pd.DataFrame(rows, columns=COLUMNS)
    out["date"] = pd.to_datetime(out["date"])
    return out, skipped


def build_overlap(calendar, trades, daily):
    """The events with both an intraday and a daily Databento surprise."""
    rows = []
    for event in calendar.itertuples():
        month, scale = target_contract(event.date)
        mine = trades[trades["event_id"] == event.date]
        if mine.empty:
            continue
        args = (mine, event.date, event.announce_utc, month, scale)
        intraday, contract = intraday_surprise(*args)
        day, _ = daily_surprise(daily, event.date, month, scale)
        if not (np.isnan(intraday) or np.isnan(day)):
            rows.append([pd.Timestamp(event.date), intraday, day, contract])
    columns = ["date", "surprise_intraday", "surprise_daily", "contract_used"]
    return pd.DataFrame(rows, columns=columns)


def overlap_correlation(overlap, start="2010-06-01", end="2018-12-31"):
    """The correlation of the intraday and daily surprises between two dates."""
    window = overlap[overlap["date"].between(pd.Timestamp(start), pd.Timestamp(end))]
    if len(window) < 3:
        return np.nan
    return float(window["surprise_intraday"].corr(window["surprise_daily"]))


def load_surprises(data_dir=DATA_DIR):
    """Load ``fomc_surprises.parquet`` from ``data_dir``."""
    return pd.read_parquet(Path(data_dir) / OUTPUT_FILE)


if __name__ == "__main__":
    calendar = load_calendar()
    trades = pd.read_parquet(DATA_DIR / "zq_event_trades.parquet")
    daily = pd.read_parquet(DATA_DIR / "futures_daily.parquet")
    surprises, skipped = build_surprises(calendar, trades, daily, load_bloomberg())
    overlap = build_overlap(calendar, trades, daily)
    surprises.to_parquet(DATA_DIR / OUTPUT_FILE, index=False)
    overlap.to_parquet(DATA_DIR / OVERLAP_FILE, index=False)
    counts = surprises.groupby(["method", "source"]).size().to_dict()
    print(f"FOMC surprises: {len(surprises)} events {counts}")
    print(
        f"Left out ({len(skipped)}): {skipped[:5]}{' ...' if len(skipped) > 5 else ''}"
    )
    print(
        f"Intraday vs daily, 2010-2018: {len(overlap)} events, correlation "
        f"{overlap_correlation(overlap):.3f}"
    )
