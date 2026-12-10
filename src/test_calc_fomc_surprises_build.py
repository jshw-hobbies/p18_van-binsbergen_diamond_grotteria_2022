"""Tests for building the FOMC surprise table. Synthetic prices."""

import numpy as np
import pandas as pd
import pytest

from calc_fomc_surprises import (
    COLUMNS,
    build_overlap,
    build_surprises,
    load_bloomberg,
    load_calendar,
    overlap_correlation,
)


def trades(rows):
    """Event trades: (time, symbol, price) rows for one event id."""
    df = pd.DataFrame(rows, columns=["ts_utc", "symbol", "price"])
    df["ts_utc"] = pd.to_datetime(df["ts_utc"], utc=True)
    df["event_id"] = "e"
    return df


def bars(rows):
    df = pd.DataFrame(rows, columns=["date", "symbol", "contract_month", "close"])
    df["date"] = pd.to_datetime(df["date"])
    df["contract_month"] = pd.to_datetime(df["contract_month"])
    df["parent"] = "ZQ"
    return df


def ff_frame():
    ff = pd.DataFrame(
        {
            "date": pd.to_datetime(
                ["2008-01-21", "2008-01-22", "2008-01-29", "2008-01-30"]
            ),
            "FF1": [96.50, 96.00, 96.20, 96.10],
            "FF2": [96.70, 96.60, 96.40, 96.20],
        }
    )
    return ff


def test_load_bloomberg_without_the_file_returns_none(tmp_path, capsys):
    assert load_bloomberg(tmp_path / "bloomberg_ff.csv") is None
    assert "left out" in capsys.readouterr().out


def write_calendar(tmp_path, rows):
    path = tmp_path / "fomc_announcements.csv"
    lines = ["date,time_et,scheduled"] + [f"{d},{t},{s}" for d, t, s in rows]
    path.write_text("\n".join(lines) + "\n")
    return path


def test_build_surprises_picks_the_method_for_each_event(tmp_path):
    calendar = load_calendar(
        write_calendar(
            tmp_path,
            [
                ("2008-01-22", "08:30", "False"),  # before the Databento data
                ("2018-03-21", "14:00", "True"),  # intraday
                ("2020-03-15", "17:00", "False"),  # no trade before it: daily
                ("2012-05-02", "14:15", "True"),  # nothing at all: left out
            ],
        )
    )
    t = trades(
        [
            ("2018-03-21 17:50:00", "ZQH8", 98.00),
            ("2018-03-21 18:20:00", "ZQH8", 97.90),
            ("2020-03-15 22:30:00", "ZQH0", 98.90),  # after the announcement only
        ]
    )
    t["event_id"] = ["2018-03-21", "2018-03-21", "2020-03-15"]
    b = bars(
        [
            ("2020-03-13", "ZQH0", "2020-03-01", 99.00),
            ("2020-03-15", "ZQH0", "2020-03-01", 98.90),
        ]
    )
    out, skipped = build_surprises(calendar, t, b, ff_frame())
    assert list(out.columns) == COLUMNS
    assert list(out["date"].dt.strftime("%Y-%m-%d")) == [
        "2008-01-22",
        "2018-03-21",
        "2020-03-15",
    ]
    assert list(out["method"]) == ["daily", "intraday", "daily"]
    assert list(out["source"]) == ["bloomberg", "databento", "databento"]
    assert list(out["scheduled"]) == [False, True, False]
    # 15 March: the March contract, scaled by 31 / 16; the rate rose by 0.10
    assert out.loc[2, "surprise"] == pytest.approx(31 / 16 * 0.10)
    assert skipped == ["2012-05-02"]


def test_overlap_and_its_correlation(tmp_path):
    calendar = load_calendar(
        write_calendar(
            tmp_path,
            [
                ("2018-01-31", "14:00", "True"),
                ("2018-03-21", "14:00", "True"),
                ("2018-05-02", "14:00", "True"),
            ],
        )
    )
    t = trades(
        [
            ("2018-01-31 18:50:00", "ZQG8", 98.00),
            ("2018-01-31 19:30:00", "ZQG8", 98.20),
            ("2018-03-21 17:50:00", "ZQH8", 98.00),
            ("2018-03-21 18:30:00", "ZQH8", 97.90),
            ("2018-05-02 17:50:00", "ZQK8", 98.00),
            ("2018-05-02 18:30:00", "ZQK8", 98.10),
        ]
    )
    t["event_id"] = ["2018-01-31"] * 2 + ["2018-03-21"] * 2 + ["2018-05-02"] * 2
    b = bars(
        [
            ("2018-01-30", "ZQG8", "2018-02-01", 98.00),
            ("2018-01-31", "ZQG8", "2018-02-01", 98.20),
            ("2018-03-20", "ZQH8", "2018-03-01", 98.00),
            ("2018-03-21", "ZQH8", "2018-03-01", 97.90),
            ("2018-05-01", "ZQK8", "2018-05-01", 98.00),
            ("2018-05-02", "ZQK8", "2018-05-01", 98.10),
        ]
    )
    overlap = build_overlap(calendar, t, b)
    assert len(overlap) == 3
    assert (overlap["surprise_intraday"] - overlap["surprise_daily"]).abs().max() < 1e-9
    assert overlap_correlation(overlap) == pytest.approx(1.0)
    assert np.isnan(overlap_correlation(overlap.head(2)))  # too few events
