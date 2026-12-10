"""Tests for the 6-month Treasury spread, on synthetic quotes."""

import numpy as np
import pandas as pd
import pytest

from calc_treasury_arbitrage import (
    build_spreads,
    one_cash_flow_yields,
    six_month_spread,
)

DAY = pd.Timestamp("2020-01-02")
BILL, NOTE, BOND = 4.0, 2.0, 1.0


def quote(itype, days, y, coupon=0.0, caldt=DAY, maturity=None):
    """One row whose dirty price gives the continuously compounded yield ``y``."""
    cash_flow = 100.0 + (coupon / 2.0 if itype != BILL else 0.0)
    price = cash_flow * np.exp(-y * days / 365.0)
    return {
        "caldt": caldt,
        "tmatdt": maturity if maturity is not None else caldt + pd.Timedelta(days=days),
        "itype": itype,
        "tcouprt": np.nan if itype == BILL else coupon,
        "price": price,
    }


def frame(*rows):
    return pd.DataFrame(list(rows))


def test_a_bill_yield_is_the_log_of_face_over_price():
    data = frame({**quote(BILL, 100, 0.0), "price": 99.0})
    out = one_cash_flow_yields(data)
    assert out["yield_cc"].iloc[0] == pytest.approx(np.log(100 / 99.0) / (100 / 365.0))


def test_a_note_pays_its_last_coupon_with_the_principal():
    data = frame({**quote(NOTE, 90, 0.0, coupon=4.0), "price": 100.5})
    out = one_cash_flow_yields(data)
    assert out["cash_flow"].iloc[0] == pytest.approx(102.0)
    assert out["yield_cc"].iloc[0] == pytest.approx(np.log(102 / 100.5) / (90 / 365.0))


def test_spread_is_note_minus_bill_in_basis_points():
    data = frame(quote(BILL, 100, 0.0100), quote(NOTE, 100, 0.0110, coupon=3.0))
    out = six_month_spread(data)
    assert out["value_bp"].iloc[0] == pytest.approx(10.0)
    assert out["n_pairs"].iloc[0] == 1


def test_a_note_below_the_bill_gives_a_negative_spread():
    data = frame(quote(BILL, 100, 0.0100), quote(NOTE, 100, 0.0095, coupon=3.0))
    assert six_month_spread(data)["value_bp"].iloc[0] == pytest.approx(-5.0)


def test_bonds_count_like_notes():
    data = frame(quote(BILL, 100, 0.0100), quote(BOND, 100, 0.0107, coupon=8.0))
    assert six_month_spread(data)["value_bp"].iloc[0] == pytest.approx(7.0)


@pytest.mark.parametrize(
    "days, kept",
    [(29, False), (30, True), (180, True), (181, False)],
)
def test_the_window_is_30_to_180_days_inclusive(days, kept):
    data = frame(quote(BILL, days, 0.01), quote(NOTE, days, 0.011, coupon=3.0))
    assert (len(six_month_spread(data)) == 1) is kept


def test_the_daily_value_is_the_median_over_the_notes():
    data = frame(
        quote(BILL, 100, 0.0100),
        quote(NOTE, 100, 0.0105, coupon=3.0),
        quote(NOTE, 100, 0.0110, coupon=2.0),
        quote(BOND, 100, 0.0200, coupon=9.0),
    )
    out = six_month_spread(data)
    assert out["value_bp"].iloc[0] == pytest.approx(10.0)
    assert out["n_pairs"].iloc[0] == 3


def test_several_bills_of_one_maturity_use_their_median_yield():
    data = frame(
        quote(BILL, 100, 0.0100),
        quote(BILL, 100, 0.0102),
        quote(BILL, 100, 0.0200),
        quote(NOTE, 100, 0.0112, coupon=3.0),
    )
    assert six_month_spread(data)["value_bp"].iloc[0] == pytest.approx(10.0)


def test_only_the_same_maturity_date_pairs():
    maturity = DAY + pd.Timedelta(days=100)
    data = frame(
        quote(BILL, 100, 0.0100),
        quote(NOTE, 100, 0.0110, coupon=3.0, maturity=maturity + pd.Timedelta(days=1)),
    )
    assert six_month_spread(data).empty


def test_only_the_same_day_pairs():
    later = DAY + pd.Timedelta(days=1)
    maturity = DAY + pd.Timedelta(days=100)
    data = frame(
        quote(BILL, 100, 0.0100, maturity=maturity),
        quote(NOTE, 99, 0.0110, coupon=3.0, caldt=later, maturity=maturity),
    )
    assert six_month_spread(data).empty


def test_each_day_gets_its_own_row():
    days = [DAY, DAY + pd.Timedelta(days=1)]
    maturity = DAY + pd.Timedelta(days=100)
    rows = []
    for d, y in zip(days, [0.0110, 0.0120]):
        n = (maturity - d).days
        rows += [
            quote(BILL, n, 0.0100, caldt=d, maturity=maturity),
            quote(NOTE, n, y, coupon=3.0, caldt=d, maturity=maturity),
        ]
    out = six_month_spread(frame(*rows))
    assert list(out["value_bp"].round(6)) == [10.0, 20.0]


def test_a_note_without_a_coupon_rate_is_dropped():
    note = {**quote(NOTE, 100, 0.0110, coupon=3.0), "tcouprt": np.nan}
    assert six_month_spread(frame(quote(BILL, 100, 0.0100), note)).empty


def test_a_row_without_a_positive_price_is_dropped():
    bad = {**quote(BILL, 100, 0.0100), "price": np.nan}
    assert six_month_spread(frame(bad, quote(NOTE, 100, 0.011, coupon=3.0))).empty


def test_the_long_output_has_the_contract_columns():
    data = frame(quote(BILL, 100, 0.0100), quote(NOTE, 100, 0.0110, coupon=3.0))
    out = build_spreads(six_month_spread(data))
    assert list(out.columns) == ["date", "spread", "value_bp"]
    assert out["spread"].tolist() == ["six_month"]
