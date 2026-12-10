"""Tests for contract_month across the four families, SR3 included."""

import pandas as pd
import pytest

from pull_databento import MONTHS_TRADED_AFTER, PARENTS, contract_month


@pytest.mark.parametrize(
    "symbol, bar_date, month",
    [
        # SR3 trades through its 3-month reference quarter, so these three bars
        # all belong to the March 2026 contract (found by Adam in review).
        ("SR3H6", "2026-02-10", "2026-03"),
        ("SR3H6", "2026-04-15", "2026-03"),
        ("SR3H6", "2026-06-10", "2026-03"),
        # After the quarter ends, the same symbol is the contract of ten years on.
        ("SR3H6", "2026-07-01", "2036-03"),
        # A serial month: February 2025, traded through May 2025.
        ("SR3G5", "2025-03-04", "2025-02"),
        ("SR3G5", "2025-05-20", "2025-02"),
        # The other families stop in their contract month, as before.
        ("ZQH6", "2026-03-10", "2026-03"),
        ("ZQH6", "2026-04-15", "2036-03"),
        ("SR1H6", "2026-03-20", "2026-03"),
        ("SR1H6", "2026-04-01", "2036-03"),
        ("GEH6", "2026-03-10", "2026-03"),
        ("GEH6", "2026-04-01", "2036-03"),
        # The ten-year reuse of a symbol, unchanged.
        ("ZQF1", "2010-06-01", "2011-01"),
        ("ZQF1", "2019-06-01", "2021-01"),
    ],
)
def test_contract_month_by_family(symbol, bar_date, month):
    assert contract_month(symbol, bar_date) == pd.Timestamp(month + "-01")


def test_every_family_has_a_trading_lag():
    assert set(MONTHS_TRADED_AFTER) == set(PARENTS)
    assert MONTHS_TRADED_AFTER["SR3"] == 3
    assert all(v == 0 for k, v in MONTHS_TRADED_AFTER.items() if k != "SR3")


def test_sr3_bars_stay_within_ten_years_of_their_contract_month():
    """No SR3 bar is labeled more than ten years before its contract month."""
    for symbol in ("SR3H6", "SR3M6", "SR3U6", "SR3Z6", "SR3G6"):
        for day in pd.date_range("2025-01-01", "2027-01-01", freq="7D"):
            gap = contract_month(symbol, day) - day
            assert gap <= pd.Timedelta(days=366 * 10), (symbol, day)
