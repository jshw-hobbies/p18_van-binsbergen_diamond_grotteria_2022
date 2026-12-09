"""Unit tests for calc_box_executable, on a synthetic chain priced at r = 3%.

Every leg is quoted mid +/- HALF_SPREAD, so buying a box costs its mid price plus
4 x HALF_SPREAD and selling it brings in the mid price minus 4 x HALF_SPREAD. That
gives exact lending and borrowing rates to test against.
"""

from itertools import combinations

import numpy as np
import pandas as pd

from calc_box_executable import executable_rates, finite_median, pair_box_rates

R_TRUE = 0.03  # continuously compounded
Q_DIV = 0.02  # dividend yield
SPOT = 4000.0
HALF_SPREAD = 0.25  # each leg: bid = mid - 0.25, ask = mid + 0.25
STRIKES = np.arange(3000.0, 5001.0, 100.0)  # 21 strikes


def make_chain(strikes=STRIKES, days=365, index="SPX"):
    """One date, index and expiry of ``clean_option_pairs`` rows, priced at R_TRUE.

    Calls get an arbitrary positive mid and puts are set by put-call parity, so
    every box's mid price is exactly W * exp(-R_TRUE * ttm).
    """
    ttm = days / 365
    disc_fwd = SPOT * np.exp(-Q_DIV * ttm) - strikes * np.exp(-R_TRUE * ttm)
    call_mid = np.maximum(disc_fwd, 0.0) + 50.0
    put_mid = call_mid - disc_fwd
    date = pd.Timestamp("2010-06-15")
    return pd.DataFrame(
        {
            "date": date,
            "index": index,
            "exdate": date + pd.Timedelta(days=days),
            "days": days,
            "ttm": ttm,
            "strike": strikes,
            "call_bid": call_mid - HALF_SPREAD,
            "call_ask": call_mid + HALF_SPREAD,
            "call_mid": call_mid,
            "put_bid": put_mid - HALF_SPREAD,
            "put_ask": put_mid + HALF_SPREAD,
            "put_mid": put_mid,
        }
    )


def test_pair_rates_match_closed_form():
    """Mid returns 3%; lending and borrowing match W*exp(-rT) +/- 4 half-spreads."""
    rates = pair_box_rates(make_chain(), ttm=1.0)
    pairs = list(combinations(STRIKES, 2))
    width = np.array([hi - lo for lo, hi in pairs])
    mid_price = width * np.exp(-R_TRUE)

    assert len(rates) == len(pairs)
    assert np.allclose(
        rates["rel_width"], [(h - lo) / ((h + lo) / 2) for lo, h in pairs]
    )
    assert np.allclose(rates["rate_mid"], R_TRUE, rtol=0, atol=1e-10)
    lend = np.log(width / (mid_price + 4 * HALF_SPREAD))
    borrow = np.log(width / (mid_price - 4 * HALF_SPREAD))
    assert np.allclose(rates["rate_lend"], lend, rtol=0, atol=1e-10)
    assert np.allclose(rates["rate_borrow"], borrow, rtol=0, atol=1e-10)


def test_wider_threshold_keeps_fewer_pairs_and_narrows_the_band():
    """Each threshold keeps exactly the pairs at least that wide.

    Wider boxes spread the same leg costs over a larger payoff, so a higher
    threshold moves the lending and borrowing rates toward the mid, which stays 3%.
    """
    out = executable_rates(make_chain()).set_index("min_rel_width")

    for min_rel_width, row in out.iterrows():
        n_wide = sum(
            (h - lo) / ((h + lo) / 2) >= min_rel_width
            for lo, h in combinations(STRIKES, 2)
        )
        assert row["n_pairs"] == n_wide
    assert np.allclose(out["rate_mid"], R_TRUE, rtol=0, atol=1e-10)
    assert (out["rate_lend"] < R_TRUE).all() and (out["rate_borrow"] > R_TRUE).all()
    assert out["rate_lend"].is_monotonic_increasing
    assert out["rate_borrow"].is_monotonic_decreasing


def test_expiry_with_too_few_wide_pairs_is_dropped():
    """An expiry whose strikes are all close together yields no row at all.

    Strikes 3900-4200 give at most a 7.4% relative width, below every threshold,
    while the full chain on another expiry is kept.
    """
    narrow = make_chain(strikes=np.arange(3900.0, 4201.0, 100.0), days=182)
    out = executable_rates(pd.concat([make_chain(), narrow], ignore_index=True))

    assert set(out["days"]) == {365}
    assert list(out["min_rel_width"]) == [0.10, 0.20, 0.30]


def test_nonpositive_box_price_gets_inf():
    """A pair whose borrowing price is pushed below zero gets rate +inf, not NaN."""
    chain = make_chain(strikes=np.array([3000.0, 4000.0, 5000.0]))
    rates = pair_box_rates(chain, chain["ttm"].iloc[0])
    assert np.isfinite(rates["rate_borrow"]).all()
    # The low call's bid enters the borrowing price of both pairs that start at
    # 3000; cutting it far below the box's value makes those prices negative.
    chain.loc[chain["strike"] == 3000.0, "call_bid"] -= 5000.0
    rates = pair_box_rates(chain, chain["ttm"].iloc[0])
    assert np.isposinf(rates["rate_borrow"]).sum() == 2
    assert np.isfinite(rates["rate_mid"]).all()  # the mids are untouched


def test_finite_median_counts_inf_instead_of_dropping_it():
    """Rates [1%, 3%, +inf]: the median is 3%. Dropping +inf would give 2%."""
    rates = pd.Series([0.01, 0.03, np.inf])
    assert finite_median(rates) == 0.03
    assert rates.replace(np.inf, np.nan).median() == 0.02  # the biased answer


def test_all_infinite_median_is_missing():
    """If most pairs have a price <= 0, the median is +inf and is stored as NaN."""
    chain = make_chain(strikes=np.array([3000.0, 4000.0, 5000.0]))
    chain["call_bid"] -= 5000.0  # every borrowing price goes negative
    out = executable_rates(chain, min_rel_widths=(0.0,), min_pairs=3)
    assert np.isnan(out["rate_borrow"].iloc[0])
    assert np.isfinite(out["rate_mid"].iloc[0])
