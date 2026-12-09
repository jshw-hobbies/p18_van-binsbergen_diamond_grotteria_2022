"""Unit tests for calc_bidask, on small synthetic quotes with known spreads."""

import pandas as pd
import pytest

from calc_bidask import daily_median_spreads, relative_spreads


def make_pairs(rows):
    """A minimal ``clean_option_pairs`` frame from (date, index, call, put) rows.

    ``call`` and ``put`` are (bid, ask) tuples, and each mid is their average, as
    in ``clean_options``.
    """
    records = []
    for date, index, (call_bid, call_ask), (put_bid, put_ask) in rows:
        records.append(
            {
                "date": pd.Timestamp(date),
                "index": index,
                "call_bid": call_bid,
                "call_ask": call_ask,
                "call_mid": (call_bid + call_ask) / 2,
                "put_bid": put_bid,
                "put_ask": put_ask,
                "put_mid": (put_bid + put_ask) / 2,
            }
        )
    return pd.DataFrame(records)


def test_relative_spread_is_ask_minus_bid_over_mid():
    """A call quoted 9.5 / 10.5 has a 10% spread; a put quoted 4.8 / 5.2, 8%."""
    pairs = make_pairs([("2010-06-15", "SPX", (9.5, 10.5), (4.8, 5.2))])
    spreads = relative_spreads(pairs).set_index("cp")["rel_spread"]
    assert spreads["C"] == pytest.approx(0.10)
    assert spreads["P"] == pytest.approx(0.08)


def test_daily_median_by_date_index_and_cp():
    """Medians are taken within each date, index and cp, and resist a cheap outlier.

    SPX calls on 2010-06-15 have spreads of 2%, 2%, 4%, 10% and 80%: the median is
    4%, while the mean (19.6%) would be pulled up by the 0.05-mid option.
    """
    spx_calls = [(99, 101), (49.5, 50.5), (19.6, 20.4), (9.5, 10.5), (0.03, 0.07)]
    rows = [("2010-06-15", "SPX", call, (95, 105)) for call in spx_calls]  # puts: 10%
    rows += [("2010-06-15", "DJX", (9.7, 10.3), (8.8, 11.2))] * 3  # 6% and 24%
    rows += [("2010-06-16", "SPX", (19.8, 20.2), (4.9, 5.1))]  # 2% and 4%
    daily = daily_median_spreads(make_pairs(rows))

    assert list(daily.columns) == ["date", "index", "cp", "med_rel_spread"]
    assert len(daily) == 6  # (SPX x 2 dates + DJX x 1 date) x (C, P)
    med = daily.set_index(["date", "index", "cp"])["med_rel_spread"]
    day1, day2 = pd.Timestamp("2010-06-15"), pd.Timestamp("2010-06-16")
    assert med[(day1, "SPX", "C")] == pytest.approx(0.04)
    assert med[(day1, "SPX", "P")] == pytest.approx(0.10)
    assert med[(day1, "DJX", "C")] == pytest.approx(0.06)
    assert med[(day1, "DJX", "P")] == pytest.approx(0.24)
    assert med[(day2, "SPX", "C")] == pytest.approx(0.02)
    assert med[(day2, "SPX", "P")] == pytest.approx(0.04)
