"""Tests for how ``contract_month`` labels a relisted GE contract (issue #57).

Eurodollar (GE) symbols are reused ten years on: ``GEZ3`` is the December 2013
contract until it stops trading, two days before the third Wednesday of December,
and the December 2023 contract after that. The successor starts trading a week or
two after the old contract expires, still within the same calendar month.
"""

import pandas as pd
import pytest

from pull_databento import contract_month


@pytest.mark.parametrize(
    ("symbol", "bar_date", "expected"),
    [
        ("GEZ3", "2013-12-16", "2013-12-01"),  # the old contract's last day
        ("GEZ3", "2013-12-17", "2023-12-01"),  # the day after: the successor
        ("GEZ3", "2013-12-30", "2023-12-01"),  # the case behind issue #57
        ("GEM0", "2010-06-14", "2010-06-01"),
        ("GEM0", "2010-06-22", "2020-06-01"),
        ("GEH2", "2012-03-19", "2012-03-01"),
        ("GEH2", "2012-03-27", "2022-03-01"),
        ("GEU1", "2011-09-19", "2011-09-01"),
        ("GEU1", "2011-09-27", "2021-09-01"),
    ],
)
def test_ge_bar_after_expiry_is_the_successor(symbol, bar_date, expected):
    assert contract_month(symbol, bar_date) == pd.Timestamp(expected)


@pytest.mark.parametrize(
    ("symbol", "bar_date", "expected"),
    [
        ("GEZ3", "2013-06-03", "2013-12-01"),  # months before the contract month
        ("GEZ3", "2014-01-06", "2023-12-01"),  # the month after: already the successor
        ("ZQZ3", "2013-12-30", "2013-12-01"),  # ZQ trades to the end of its month
        ("SR3H6", "2026-06-15", "2026-03-01"),  # SR3 keeps its 3-month lag
        ("SR3H6", "2026-07-01", "2036-03-01"),
    ],
)
def test_other_labels_do_not_change(symbol, bar_date, expected):
    assert contract_month(symbol, bar_date) == pd.Timestamp(expected)


def test_last_trading_day_is_two_days_before_the_third_wednesday():
    from pull_databento import last_trading_day

    assert last_trading_day(2013, 12) == pd.Timestamp("2013-12-16")
    assert last_trading_day(2010, 3) == pd.Timestamp("2010-03-15")
    assert last_trading_day(2012, 3) == pd.Timestamp("2012-03-19")
