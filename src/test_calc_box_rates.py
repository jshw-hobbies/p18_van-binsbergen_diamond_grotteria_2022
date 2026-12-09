"""Synthetic box-spread test: a chain priced at r = 3% must come back as 3%.

Issue #4. The test builds a synthetic option chain where put-call parity holds
exactly at a known rate, then checks that the box-rate estimator in
``calc_box_rates`` recovers that rate.

Put-call parity with a continuous dividend yield q:

    P - C = K * exp(-r * ttm) - S * exp(-q * ttm)

so P - C is a straight line in K with slope exp(-r * ttm). The estimator's
median pairwise slope should therefore return exp(-r * ttm), and
r = -ln(slope) / ttm should return r.

``calc_box_rates`` isn't implemented yet, so the two estimator tests are marked
``xfail(strict=True)``: CI stays green now, and the tests fail as soon as the
estimator works, which is the reminder to remove the markers.
"""

import numpy as np
import pandas as pd
import pytest

R_TRUE = 0.03  # the known rate, continuously compounded
Q_DIV = 0.02  # dividend yield, so the test checks dividends drop out
SPOT = 4000.0  # index level
DAYS = (60, 182, 365, 730)  # expiries in calendar days (ACT/365)
STRIKES = np.arange(3000.0, 5001.0, 100.0)  # 21 strikes
HALF_SPREAD = 0.25  # bid = mid - 0.25, ask = mid + 0.25 (for later bid/ask tests)

NOISE_SD = 0.01  # noise on each mid price: 1 cent
TOL_EXACT = 1e-10  # exact prices: only floating-point error
TOL_NOISY = 2e-4  # noisy prices: 2bp, small next to the paper's ~40bp effect

XFAIL = pytest.mark.xfail(strict=True, reason="calc_box_rates not implemented yet")


def make_synthetic_pairs(noise_sd=0.0, seed=0):
    """A synthetic ``clean_option_pairs`` frame priced at ``R_TRUE``.

    One row per expiry and strike, with the columns ``clean_options`` writes.
    Calls get an arbitrary positive price, and puts are set from put-call
    parity, so parity holds exactly. The estimator only uses P - C, so no
    option-pricing model is needed. ``noise_sd`` adds independent normal noise
    (in index points) to each call and put mid, with a fixed ``seed``.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for days in DAYS:
        ttm = days / 365
        disc_fwd = SPOT * np.exp(-Q_DIV * ttm) - STRIKES * np.exp(-R_TRUE * ttm)
        call_mid = np.maximum(disc_fwd, 0.0) + 50.0  # positive, any value works
        put_mid = call_mid - disc_fwd  # parity: P = C + K e^{-rT} - S e^{-qT}
        call_mid = call_mid + rng.normal(0.0, noise_sd, STRIKES.size)
        put_mid = put_mid + rng.normal(0.0, noise_sd, STRIKES.size)
        rows.append(
            pd.DataFrame(
                {
                    "date": pd.Timestamp("2010-06-15"),
                    "index": "SPX",
                    "secid": 108105,
                    "root": "SPX",
                    "settlement": "AM",
                    "exdate": pd.Timestamp("2010-06-15") + pd.Timedelta(days=days),
                    "days": days,
                    "ttm": ttm,
                    "strike": STRIKES,
                    "call_bid": call_mid - HALF_SPREAD,
                    "call_ask": call_mid + HALF_SPREAD,
                    "put_bid": put_mid - HALF_SPREAD,
                    "put_ask": put_mid + HALF_SPREAD,
                    "call_mid": call_mid,
                    "put_mid": put_mid,
                }
            )
        )
    return pd.concat(rows, ignore_index=True)


@XFAIL
def test_exact_chain_returns_3pct():
    """With exact parity prices, every expiry returns 3% to about 1e-10."""
    from calc_box_rates import estimate_by_expiry

    rates = estimate_by_expiry(make_synthetic_pairs())
    assert len(rates) == len(DAYS)
    assert np.allclose(rates["rate_ts"], R_TRUE, rtol=0, atol=TOL_EXACT)


@XFAIL
def test_noisy_chain_returns_3pct_within_2bp():
    """With 1 cent of symmetric noise on each mid, every expiry is within 2bp."""
    from calc_box_rates import estimate_by_expiry

    rates = estimate_by_expiry(make_synthetic_pairs(noise_sd=NOISE_SD, seed=42))
    assert len(rates) == len(DAYS)
    assert np.allclose(rates["rate_ts"], R_TRUE, rtol=0, atol=TOL_NOISY)


def test_synthetic_chain_satisfies_parity():
    """The fixture itself: P - C equals K e^{-rT} - S e^{-qT} at every strike.

    This runs now (no xfail), so a bug in ``make_synthetic_pairs`` can't hide
    behind the xfail markers on the estimator tests.
    """
    pairs = make_synthetic_pairs()
    disc_fwd = SPOT * np.exp(-Q_DIV * pairs["ttm"]) - pairs["strike"] * np.exp(
        -R_TRUE * pairs["ttm"]
    )
    parity_gap = (pairs["put_mid"] - pairs["call_mid"]) + disc_fwd
    assert len(pairs) == len(DAYS) * len(STRIKES)
    assert np.allclose(parity_gap, 0.0, rtol=0, atol=1e-9)