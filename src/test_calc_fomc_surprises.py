"""Tests for the surprise formulas of calc_fomc_surprises. Synthetic prices."""

import numpy as np
import pandas as pd
import pytest

from calc_fomc_surprises import (
    bloomberg_surprise,
    daily_surprise,
    intraday_surprise,
    target_contract,
)


def utc(text):
    return pd.Timestamp(text, tz="UTC")


def trades(rows):
    """Event trades: (time, symbol, price) rows for one event id."""
    df = pd.DataFrame(rows, columns=["ts_utc", "symbol", "price"])
    df["ts_utc"] = pd.to_datetime(df["ts_utc"], utc=True)
    df["event_id"] = "e"
    return df


@pytest.mark.parametrize(
    "date, month, scale",
    [
        ("2018-03-21", "2018-03", 31 / 10),
        ("2018-03-24", "2018-03", 31 / 7),  # D - d = 7: still the current month
        ("2018-03-25", "2018-04", 1.0),  # the last 7 days of a 31-day month
        ("2018-04-23", "2018-04", 30 / 7),
        ("2018-04-24", "2018-05", 1.0),  # the last 7 days of a 30-day month
        ("2019-02-21", "2019-02", 28 / 7),
        ("2019-02-22", "2019-03", 1.0),
        ("2020-02-22", "2020-02", 29 / 7),  # a leap year
        ("2020-02-23", "2020-03", 1.0),
        ("2018-12-31", "2019-01", 1.0),  # across the year end
    ],
)
def test_target_contract_follows_the_7_day_rule(date, month, scale):
    got_month, got_scale = target_contract(date)
    assert got_month == pd.Timestamp(month + "-01")
    assert got_scale == pytest.approx(scale)


def test_intraday_surprise_scales_and_has_the_right_sign():
    """A fall in the price of 0.10 is a rise in the rate: a positive surprise."""
    month, scale = target_contract("2018-03-21")
    t = trades(
        [
            ("2018-03-21 17:49:59", "ZQH8", 98.30),  # an earlier trade: not the last
            ("2018-03-21 17:50:00", "ZQH8", 98.00),  # exactly 10 min before: the last
            ("2018-03-21 17:55:00", "ZQH8", 97.00),  # too close to the announcement
            ("2018-03-21 18:10:00", "ZQH8", 96.00),  # too early after it
            ("2018-03-21 18:20:00", "ZQH8", 97.90),  # exactly 20 min after: the first
            ("2018-03-21 18:30:00", "ZQH8", 95.00),
        ]
    )
    got, contract = intraday_surprise(
        t, "2018-03-21", utc("2018-03-21 18:00"), month, scale
    )
    assert contract == "ZQH8"
    assert got == pytest.approx(3.1 * 0.10)


def test_intraday_surprise_uses_the_next_contract_in_the_last_7_days():
    month, scale = target_contract("2018-03-28")
    assert scale == 1.0
    t = trades(
        [
            ("2018-03-28 17:00:00", "ZQH8", 98.00),  # the current month: ignored
            ("2018-03-28 19:00:00", "ZQH8", 90.00),
            ("2018-03-28 17:00:00", "ZQJ8", 97.50),  # the next month: used
            ("2018-03-28 19:00:00", "ZQJ8", 97.40),
        ]
    )
    got, contract = intraday_surprise(
        t, "2018-03-28", utc("2018-03-28 18:00"), month, scale
    )
    assert contract == "ZQJ8"
    assert got == pytest.approx(0.10)


def test_intraday_surprise_is_missing_without_a_trade_on_each_side():
    month, scale = target_contract("2018-03-21")
    announce = utc("2018-03-21 18:00")
    only_after = trades([("2018-03-21 18:30:00", "ZQH8", 97.9)])
    only_before = trades([("2018-03-21 17:00:00", "ZQH8", 98.0)])
    other_contract = trades([("2018-03-21 17:00:00", "ZQM8", 98.0)])
    assert np.isnan(
        intraday_surprise(only_after, "2018-03-21", announce, month, scale)[0]
    )
    assert np.isnan(
        intraday_surprise(only_before, "2018-03-21", announce, month, scale)[0]
    )
    assert np.isnan(
        intraday_surprise(other_contract, "2018-03-21", announce, month, scale)[0]
    )


def bars(rows):
    df = pd.DataFrame(rows, columns=["date", "symbol", "contract_month", "close"])
    df["date"] = pd.to_datetime(df["date"])
    df["contract_month"] = pd.to_datetime(df["contract_month"])
    df["parent"] = "ZQ"
    return df


def test_daily_surprise_is_close_to_close_from_the_previous_bar():
    month, scale = target_contract("2018-03-21")
    b = bars(
        [
            ("2018-03-19", "ZQH8", "2018-03-01", 98.50),
            ("2018-03-20", "ZQH8", "2018-03-01", 98.00),
            ("2018-03-21", "ZQH8", "2018-03-01", 97.90),
            ("2018-03-20", "ZQJ8", "2018-04-01", 50.00),  # another month: ignored
        ]
    )
    got, contract = daily_surprise(b, "2018-03-21", month, scale)
    assert contract == "ZQH8"
    assert got == pytest.approx(3.1 * 0.10)
    assert np.isnan(daily_surprise(b, "2018-03-19", month, scale)[0])  # no previous bar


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


def test_bloomberg_surprise_uses_ff1_in_the_month_and_ff2_in_the_last_7_days():
    ff = ff_frame()
    month, scale = target_contract("2008-01-22")  # 31 - 22 = 9: January, scaled
    got, column = bloomberg_surprise(ff, "2008-01-22", month, scale)
    assert column == "FF1"
    assert got == pytest.approx(31 / 9 * 0.50)
    month, scale = target_contract("2008-01-30")  # 1 day left: February, unscaled
    got, column = bloomberg_surprise(ff, "2008-01-30", month, scale)
    assert column == "FF2"
    assert got == pytest.approx(0.20)
