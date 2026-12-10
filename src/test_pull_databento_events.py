"""Tests for the event windows of pull_databento: time zones, queries, tidy."""

import pandas as pd
import pytest

from pull_databento import (
    announcement_utc,
    assert_window_is_small,
    load_events,
    select_events,
    tidy_event_trades,
    window_query,
)

TRADE_COLUMNS = ["event_id", "ts_utc", "ts_et", "symbol", "price", "size"]


def write_calendar(tmp_path, rows):
    """A calendar file in the format of ``data_manual/fomc_announcements.csv``."""
    path = tmp_path / "fomc_announcements.csv"
    lines = ["date,time_et,scheduled"] + [f"{d},{t},True" for d, t in rows]
    path.write_text("\n".join(lines) + "\n")
    return path


def make_trades(rows):
    """Trades in the shape of ``get_range(...).to_df().reset_index()``."""
    df = pd.DataFrame(rows, columns=["ts_event", "symbol", "price", "size"])
    df["ts_event"] = pd.to_datetime(df["ts_event"], utc=True)
    return df


@pytest.mark.parametrize(
    "date, time_et, utc",
    [
        ("2018-01-31", "14:00", "2018-01-31 19:00"),  # winter: UTC-5
        ("2018-03-21", "14:00", "2018-03-21 18:00"),  # summer: UTC-4
        ("2018-03-11", "14:00", "2018-03-11 18:00"),  # the morning DST began
        ("2018-11-04", "14:00", "2018-11-04 19:00"),  # the morning DST ended
        ("2020-03-03", "10:00", "2020-03-03 15:00"),  # emergency cut, still winter
        ("2020-03-15", "17:00", "2020-03-15 21:00"),  # a week after DST began
    ],
)
def test_announcement_utc_follows_daylight_saving(date, time_et, utc):
    got = announcement_utc(date, time_et)
    assert got == pd.Timestamp(utc, tz="UTC")
    assert got.tz is not None


def test_load_events_builds_the_window_around_the_utc_time(tmp_path):
    path = write_calendar(tmp_path, [("2018-01-31", "14:00"), ("2018-03-21", "14:00")])
    events = load_events(path, window_minutes=120)
    assert list(events["event_id"]) == ["2018-01-31", "2018-03-21"]
    assert events.loc[0, "start"] == pd.Timestamp("2018-01-31 17:00", tz="UTC")
    assert events.loc[0, "end"] == pd.Timestamp("2018-01-31 21:00", tz="UTC")
    assert events.loc[1, "start"] == pd.Timestamp("2018-03-21 16:00", tz="UTC")
    assert events.loc[1, "end"] == pd.Timestamp("2018-03-21 20:00", tz="UTC")


def test_select_events_keeps_only_windows_inside_the_data(tmp_path):
    path = write_calendar(
        tmp_path,
        [("2010-06-05", "14:00"), ("2010-06-23", "14:15"), ("2025-08-29", "23:00")],
    )
    events = load_events(path, window_minutes=120)
    kept = select_events(events, "2010-06-06", "2025-08-30")
    # the first window starts before the data does, the last ends after it
    assert list(kept["event_id"]) == ["2010-06-23"]


def test_window_query_is_one_dict_in_utc(tmp_path):
    path = write_calendar(tmp_path, [("2018-03-21", "14:00")])
    event = load_events(path, window_minutes=120).iloc[0]
    assert window_query(event) == {
        "dataset": "GLBX.MDP3",
        "symbols": ["ZQ.FUT"],
        "stype_in": "parent",
        "schema": "trades",
        "start": "2018-03-21T16:00:00",
        "end": "2018-03-21T20:00:00",
    }


def test_window_size_guard_aborts_above_the_limit():
    assert_window_is_small(10_000, "2018-03-21")
    with pytest.raises(SystemExit) as stopped:
        assert_window_is_small(500_001, "2018-03-21")
    assert "ABORTING" in str(stopped.value.code)


def test_tidy_event_trades_keeps_zq_outrights_and_adds_eastern_time():
    trades = make_trades(
        [
            ("2018-03-21T18:00:02Z", "ZQJ8", 98.25, 5),
            ("2018-03-21T18:00:01Z", "ZQK8", 98.20, 2),
            ("2018-03-21T18:00:01Z", "ZQJ8-ZQK8", 0.05, 1),  # calendar spread
            ("2018-03-21T18:00:03Z", "ZNM8", 120.0, 1),  # another family
        ]
    )
    out = tidy_event_trades(trades, "2018-03-21")
    assert list(out.columns) == TRADE_COLUMNS
    assert list(out["symbol"]) == ["ZQK8", "ZQJ8"]  # sorted by time
    assert set(out["event_id"]) == {"2018-03-21"}
    assert out.loc[0, "ts_et"].hour == 14  # 18:00 UTC is 14:00 EDT


def test_tidy_event_trades_converts_across_a_daylight_saving_change():
    """19:00 UTC on 10 March 2018 is 14:00 EST; 18:00 UTC on the 12th is 14:00 EDT."""
    trades = make_trades(
        [
            ("2018-03-10T19:00:00Z", "ZQJ8", 98.0, 1),
            ("2018-03-12T18:00:00Z", "ZQJ8", 98.0, 1),
        ]
    )
    out = tidy_event_trades(trades, "x")
    assert list(out["ts_et"].dt.hour) == [14, 14]
    assert list(out["ts_et"].dt.strftime("%z")) == ["-0500", "-0400"]


def test_tidy_event_trades_of_an_empty_window_has_the_columns():
    out = tidy_event_trades(make_trades([]), "2020-03-15")
    assert out.empty
    assert list(out.columns) == TRADE_COLUMNS
