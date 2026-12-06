"""Tests for clean_options: each filter, the maturity convention, and the outputs.

Everything runs offline on synthetic quotes laid out like the raw files that
pull_optionmetrics writes.
"""

import itertools

import pandas as pd
import pytest

import clean_options as co
import pull_optionmetrics as pom

SPX, DJX = pom.INDEXES["SPX"], pom.INDEXES["DJX"]
_optionids = itertools.count(1)


def quote(
    date="2016-03-01",
    exdate="2016-09-16",
    strike=2000,
    cp="C",
    bid=10.0,
    ask=10.5,
    **kw,
):
    """One raw quote, with WRDS's columns and units (strike x 1000)."""
    row = {
        "secid": SPX,
        "date": pd.Timestamp(date),
        "exdate": pd.Timestamp(exdate),
        "cp_flag": cp,
        "strike_price": strike * 1000.0,
        "best_bid": bid,
        "best_offer": ask,
        "volume": 1.0,
        "open_interest": 10.0,
        "optionid": next(_optionids),
        "symbol": "SPX 160916C2000000",
        "am_settlement": 1.0,
        "ss_flag": "0",
        "expiry_indicator": None,
    }
    row.update(kw)
    return row


def frame(rows):
    df = pd.DataFrame(rows)
    # WRDS returns nullable dtypes; mimic them where a test needs a missing value.
    return df.astype(
        {"am_settlement": "Float64", "best_bid": "Float64", "best_offer": "Float64"}
    )


def chain(n_strikes, exdate="2016-09-16", date="2016-03-01", secid=SPX, **kw):
    """A call and a put at each of ``n_strikes`` strikes."""
    return [
        quote(date=date, exdate=exdate, strike=1800 + 25 * i, cp=cp, secid=secid, **kw)
        for i in range(n_strikes)
        for cp in ("C", "P")
    ]


def test_f1_keeps_standard_am_settled_contracts_and_divides_the_strike():
    quotes = frame(
        [
            quote(strike=2000),  # keep
            quote(am_settlement=0.0),  # PM-settled (SPXW): drop
            quote(am_settlement=None),  # unknown settlement: drop
            quote(ss_flag="1"),  # nonstandard contract: drop
        ]
    )
    out = co.f1_universe(quotes)
    assert len(out) == 1
    assert out["strike"].tolist() == [2000.0]


def test_f2_keeps_a_positive_bid_below_the_ask():
    quotes = frame(
        [
            quote(bid=1.0, ask=1.1),  # keep
            quote(bid=0.0, ask=0.05),  # no bid: drop
            quote(bid=1.0, ask=1.0),  # locked: drop
            quote(bid=1.2, ask=1.0),  # crossed: drop
            quote(bid=None, ask=1.0),  # missing: drop
        ]
    )
    assert co.f2_valid_quotes(quotes)["best_bid"].tolist() == [1.0]


def test_settlement_date_moves_saturdays_to_friday_only():
    exdates = pd.Series(pd.to_datetime(["2014-12-20", "2016-01-15", "2019-04-18"]))
    got = co.settlement_date(exdates).dt.strftime("%Y-%m-%d").tolist()
    # Saturday -> Friday; a Friday and a holiday-shifted Thursday are unchanged.
    assert got == ["2014-12-19", "2016-01-15", "2019-04-18"]


def test_f3_keeps_maturities_in_the_window():
    date = pd.Timestamp("2016-03-02")  # a Wednesday, so no exdate below is a Saturday
    offsets = [co.MIN_DAYS - 1, co.MIN_DAYS, co.MAX_DAYS, co.MAX_DAYS + 1]
    exdates = [date + pd.Timedelta(days=d) for d in offsets]
    assert all(e.dayofweek != 5 for e in exdates)
    out = co.f3_maturity(frame([quote(date=date, exdate=e) for e in exdates]))
    assert out["days"].tolist() == [co.MIN_DAYS, co.MAX_DAYS]
    assert (out["ttm"] == out["days"] / 365).all()


def test_f3_drops_a_saturday_expiry_one_day_short():
    """A Saturday exdate 30 days out settles on day 29, so it is dropped."""
    date = pd.Timestamp("2014-11-20")  # a Thursday
    saturday = pd.Timestamp("2014-12-20")  # 30 days later; settles Fri 12-19
    assert saturday.dayofweek == 5 and (saturday - date).days == co.MIN_DAYS
    out = co.f3_maturity(frame([quote(date=date, exdate=saturday)]))
    assert out.empty


def test_f4_matches_calls_with_puts_and_drops_ambiguous_strikes():
    quotes = co.f3_maturity(
        co.f1_universe(
            frame(
                [
                    quote(strike=2000, cp="C", bid=10.0, ask=11.0),
                    quote(strike=2000, cp="P", bid=4.0, ask=5.0),
                    quote(strike=2100, cp="C"),  # no put: drop
                    quote(strike=2200, cp="C"),  # two calls: ambiguous, drop
                    quote(strike=2200, cp="C"),
                    quote(strike=2200, cp="P"),
                ]
            )
        )
    )
    pairs = co.f4_pairs(quotes)
    assert pairs["strike"].tolist() == [2000.0]
    row = pairs.iloc[0]
    assert (row["call_mid"], row["put_mid"]) == (10.5, 4.5)
    assert pairs["call_bid"].dtype == "float64" and pairs["days"].dtype == "int64"


def _pairs(call=(10.0, 11.0), put=(4.0, 5.0), n=1):
    rows = []
    for i in range(n):
        rows += [
            quote(strike=2000 + 25 * i, cp="C", bid=call[0], ask=call[1]),
            quote(strike=2000 + 25 * i, cp="P", bid=put[0], ask=put[1]),
        ]
    return co.f4_pairs(co.f3_maturity(co.f1_universe(frame(rows))))


def test_f5_caps_each_legs_ask_at_one_and_a_half_times_its_bid():
    edge = _pairs(call=(10.0, 15.0), put=(4.0, 6.0))  # exactly 1.5x: keep
    wide_call = _pairs(call=(10.0, 15.1))
    wide_put = _pairs(put=(4.0, 6.1))
    assert len(co.f5_spread_cap(edge)) == 1
    assert co.f5_spread_cap(wide_call).empty and co.f5_spread_cap(wide_put).empty


def test_f6_keeps_expiries_with_enough_strikes():
    pairs = co.f4_pairs(
        co.f3_maturity(
            co.f1_universe(
                frame(
                    chain(co.MIN_STRIKES, exdate="2016-09-16")
                    + chain(co.MIN_STRIKES - 1, exdate="2016-12-16")
                )
            )
        )
    )
    out = co.f6_depth(pairs)
    assert set(out["exdate"]) == {pd.Timestamp("2016-09-16")}
    assert len(out) == co.MIN_STRIKES


def _write_raw(tmp_path, index, year, rows, rows_universe):
    df = frame(rows)
    query = pom.build_opprcd_query(pom.INDEXES[index], year)
    pom.write_raw(df, pom.raw_path(index, year, tmp_path), query, rows_universe)


def test_clean_all_writes_the_contract_and_a_consistent_funnel(tmp_path):
    spx = chain(6) + [quote(am_settlement=0.0), quote(bid=0.0)]  # 2 quotes F1/F2 drop
    djx = chain(5, secid=DJX) + chain(3, secid=DJX, exdate="2016-12-16")  # F6 drops 3
    _write_raw(tmp_path, "SPX", 2016, spx, rows_universe=100)
    _write_raw(tmp_path, "DJX", 2016, djx, rows_universe=50)

    pairs, funnel = co.clean_all(tmp_path, years=[2016])

    assert list(pairs.columns) == co.COLUMNS
    assert pairs.groupby("index").size().to_dict() == {"SPX": 6, "DJX": 5}
    assert set(pairs["root"]) == {"SPX", "DJX"} and set(pairs["settlement"]) == {"AM"}
    assert pairs["secid"].dtype == "int64" and pairs["call_mid"].dtype == "float64"

    names = ["F0 SQL maturity window"] + [name for name, _ in co.FILTERS]
    for index, rows_universe in (("SPX", 100), ("DJX", 50)):
        f = funnel[funnel["index"] == index]
        assert f["filter"].tolist() == names
        assert f["rows_in"].iloc[0] == rows_universe
        # Each filter starts from what the previous one kept.
        assert (
            f["rows_in"].iloc[1:].to_numpy() == f["rows_out"].iloc[:-1].to_numpy()
        ).all()
        assert f["rows_out"].iloc[-1] == 2 * (pairs["index"] == index).sum()


def test_clean_all_needs_files_from_the_pull(tmp_path):
    with pytest.raises(FileNotFoundError, match="pull_optionmetrics"):
        co.clean_all(tmp_path, years=[2016])
