"""Synthetic box-spread test: a chain priced at r = 3% must come back as 3%.

Issue #4. The test builds a synthetic option chain where put-call parity holds
exactly at a known rate, then checks that the box-rate estimator in
``calc_box_rates`` recovers that rate.

Put-call parity with a continuous dividend yield q:

    P - C = K * exp(-r * ttm) - S * exp(-q * ttm)

so P - C is a straight line in K with slope exp(-r * ttm). The estimator's
median pairwise slope should therefore return exp(-r * ttm), and
r = -ln(slope) / ttm should return r.

The tests after the fixture's own check cover the rest of ``calc_box_rates``:
grouping, the OLS diagnostics, robustness to an outlier, pairs without a
finite rate, the fixed-tenor interpolation and the 1.5x quote rule.
"""

import numpy as np
import pandas as pd
import pytest

import calc_box_rates as cbr

R_TRUE = 0.03  # the known rate, continuously compounded
Q_DIV = 0.02  # dividend yield, so the test checks dividends drop out
SPOT = 4000.0  # index level
DAYS = (60, 182, 365, 730)  # expiries in calendar days (ACT/365)
STRIKES = np.arange(3000.0, 5001.0, 100.0)  # 21 strikes
HALF_SPREAD = 0.25  # bid = mid - 0.25, ask = mid + 0.25 (for later bid/ask tests)

NOISE_SD = 0.01  # noise on each mid price: 1 cent
TOL_EXACT = 1e-10  # exact prices: only floating-point error
TOL_NOISY = 2e-4  # noisy prices: 2bp, small next to the paper's ~40bp effect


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


def test_exact_chain_returns_3pct():
    """With exact parity prices, every expiry returns 3% to about 1e-10."""
    rates = cbr.estimate_by_expiry(make_synthetic_pairs())
    assert len(rates) == len(DAYS)
    assert np.allclose(rates["rate_ts"], R_TRUE, rtol=0, atol=TOL_EXACT)


def test_noisy_chain_returns_3pct_within_2bp():
    """With 1 cent of symmetric noise on each mid, every expiry is within 2bp."""
    rates = cbr.estimate_by_expiry(make_synthetic_pairs(noise_sd=NOISE_SD, seed=42))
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


def chain_at(rate, date="2010-06-15", index="SPX", days=182, strikes=STRIKES):
    """One date and expiry priced exactly at ``rate``, like ``make_synthetic_pairs``."""
    ttm = days / 365
    disc_fwd = SPOT * np.exp(-Q_DIV * ttm) - strikes * np.exp(-rate * ttm)
    call_mid = np.maximum(disc_fwd, 0.0) + 50.0
    put_mid = call_mid - disc_fwd
    date = pd.Timestamp(date)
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
            "put_bid": put_mid - HALF_SPREAD,
            "put_ask": put_mid + HALF_SPREAD,
            "call_mid": call_mid,
            "put_mid": put_mid,
        }
    )


def test_each_date_and_index_is_estimated_separately():
    """Three chains at different rates, rows shuffled: each gets its own rate."""
    chains = pd.concat(
        [
            chain_at(0.01, date="2010-06-15", index="SPX"),
            chain_at(0.05, date="2010-06-16", index="SPX"),
            chain_at(0.03, date="2010-06-15", index="DJX"),
        ],
        ignore_index=True,
    ).sample(frac=1.0, random_state=0)
    out = cbr.estimate_by_expiry(chains)
    assert list(out.columns) == cbr.COLUMNS
    rates = out.set_index([out["date"].dt.strftime("%Y-%m-%d"), "index"])["rate_ts"]
    expected = {
        ("2010-06-15", "SPX"): 0.01,
        ("2010-06-16", "SPX"): 0.05,
        ("2010-06-15", "DJX"): 0.03,
    }
    assert len(rates) == len(expected)
    for key, rate in expected.items():
        assert rates[key] == pytest.approx(rate, abs=TOL_EXACT)


def test_ols_diagnostics_on_an_exact_chain():
    """Exact prices: OLS returns 3%, an R² of 1 and a standard error of 0."""
    row = cbr.estimate_by_expiry(chain_at(R_TRUE)).iloc[0]
    assert row["rate_ols"] == pytest.approx(R_TRUE, abs=TOL_EXACT)
    assert row["r2_ols"] == pytest.approx(1.0, abs=1e-12)
    assert row["se_ols"] < 1e-10
    assert row["n_strikes"] == len(STRIKES)
    assert row["n_pairs"] == len(STRIKES) * (len(STRIKES) - 1) // 2


def test_se_ols_is_the_regression_standard_error_of_the_rate():
    """se_ols is se(beta) / (beta T), and close to the paper's eq. (16).

    The reference fits P - C = a + b K by least squares with numpy, and takes
    the slope's standard error from s² (X'X)^-1. Eq. (16) approximates the same
    quantity by sqrt((1/R² - 1) / (N T²)); with N = 21 strikes the two differ
    only by the degrees of freedom, sqrt(N / (N - 2)), about 5%.
    """
    pairs = chain_at(R_TRUE, days=365)
    pairs["put_mid"] += np.random.default_rng(1).normal(0.0, 0.5, len(pairs))
    row = cbr.estimate_by_expiry(pairs).iloc[0]

    k = pairs["strike"].to_numpy()
    y = (pairs["put_mid"] - pairs["call_mid"]).to_numpy()
    x = np.column_stack([np.ones_like(k), k])
    coef, ssr, *_ = np.linalg.lstsq(x, y, rcond=None)
    cov = ssr[0] / (len(k) - 2) * np.linalg.inv(x.T @ x)
    beta, ttm = coef[1], 1.0
    assert row["rate_ols"] == pytest.approx(-np.log(beta) / ttm, abs=1e-12)
    assert row["se_ols"] == pytest.approx(np.sqrt(cov[1, 1]) / (beta * ttm), rel=1e-8)
    eq16 = np.sqrt((1 / row["r2_ols"] - 1) / (len(k) * ttm**2))
    assert row["se_ols"] == pytest.approx(eq16, rel=0.06)


def test_theil_sen_ignores_one_bad_quote_that_moves_ols():
    """A put mid 20 points off at the top strike: Theil-Sen stays at 3%, OLS moves.

    The bad strike enters 20 of the 210 pairs, on both sides of the median, so
    the median is still an exact pair. OLS moves by about 50bp.
    """
    pairs = chain_at(R_TRUE)
    pairs.loc[pairs["strike"] == STRIKES.max(), "put_mid"] += 20.0
    row = cbr.estimate_by_expiry(pairs).iloc[0]
    assert row["rate_ts"] == pytest.approx(R_TRUE, abs=TOL_EXACT)
    assert abs(row["rate_ols"] - R_TRUE) > 1e-3


def test_a_box_with_a_nonpositive_slope_has_an_infinite_rate():
    """Nonpositive slopes rank above every finite rate instead of being dropped.

    Strikes 1, 2, 3 with P - C = 0, -1, 0.5: the slopes are -1, 0.25 and 1.5,
    so the rates are +inf, ln 4 and -ln 1.5. The median is ln 4; dropping the
    first pair would give the mean of the other two instead.
    """
    strike = np.array([1.0, 2.0, 3.0])
    pc = np.array([0.0, -1.0, 0.5])
    rates = cbr.pairwise_rates(strike, pc, 1.0)
    assert np.isposinf(rates[0])
    assert cbr.theil_sen_rate(strike, pc, 1.0) == pytest.approx(np.log(4.0))


def test_rate_is_missing_when_most_boxes_have_no_finite_rate():
    """P - C falling in the strike: every slope is negative, so no rate."""
    pairs = chain_at(R_TRUE)
    pairs["put_mid"] = pairs["call_mid"] - pairs["strike"] / 1000
    row = cbr.estimate_by_expiry(pairs).iloc[0]
    assert np.isnan(row["rate_ts"])
    assert np.isnan(row["rate_ols"])


def test_a_repeated_strike_is_an_error():
    """clean_options leaves one pair per strike; a repeat means a bad input."""
    pairs = chain_at(R_TRUE)
    with pytest.raises(ValueError, match="repeated strike"):
        cbr.estimate_by_expiry(pd.concat([pairs, pairs.iloc[[3]]]))


def expiries(days_and_rates, date="2010-06-15", index="SPX"):
    """A ``box_rates_by_expiry`` frame for one date, from ``(days, rate_ts)`` pairs."""
    date = pd.Timestamp(date)
    return pd.DataFrame(
        {
            "date": date,
            "index": index,
            "exdate": [date + pd.Timedelta(days=d) for d, _ in days_and_rates],
            "days": [d for d, _ in days_and_rates],
            "ttm": [d / 365 for d, _ in days_and_rates],
            "rate_ts": [r for _, r in days_and_rates],
        }
    )


def tenor_rates(by_expiry, tenors_m):
    """``interpolate_tenors`` as a dict from tenor_m to rate."""
    out = cbr.interpolate_tenors(by_expiry, tenors_m=tenors_m)
    return dict(zip(out["tenor_m"], out["rate"]))


def test_interpolation_is_linear_between_the_two_closest_expiries():
    """6m = 182.5 days lies halfway between 100 and 265 days: the mean rate."""
    by_expiry = expiries([(30, 0.10), (100, 0.02), (265, 0.03), (400, 0.10)])
    assert tenor_rates(by_expiry, (6,)) == {6: pytest.approx(0.025)}


def test_an_expiry_at_the_tenor_is_used_as_is():
    """An expiry 365 days out is the 12-month rate, whatever its neighbours."""
    by_expiry = expiries([(200, 0.10), (365, 0.02), (500, 0.10)])
    assert tenor_rates(by_expiry, (12,)) == {12: pytest.approx(0.02)}


def test_no_extrapolation_beyond_the_shortest_or_longest_expiry():
    """3m (91.25 days) and 30m (912.5 days) are outside 100 to 400 days."""
    by_expiry = expiries([(100, 0.02), (400, 0.03)])
    assert set(tenor_rates(by_expiry, (3, 6, 12, 30))) == {6, 12}


def test_no_interpolation_across_a_gap_wider_than_max_gap_days():
    """Expiries 372 days apart bracket 6m and 12m, but too widely.

    371 days (53 weeks, two third-Friday expiries a 53-week year apart) is
    allowed.
    """
    assert cbr.MAX_GAP_DAYS == 371
    assert tenor_rates(expiries([(100, 0.02), (472, 0.03)]), (6, 12)) == {}
    assert set(tenor_rates(expiries([(100, 0.02), (471, 0.03)]), (6, 12))) == {6, 12}


def test_expiries_without_a_rate_are_skipped_and_same_day_expiries_averaged():
    """A missing rate at 180 days is skipped; two expiries at 300 days are averaged."""
    by_expiry = expiries([(65, 0.02), (180, np.nan), (300, 0.03), (300, 0.05)])
    # 6m = 182.5 days, between 65 (2%) and 300 (the average, 4%): weight 0.5.
    assert tenor_rates(by_expiry, (6,)) == {6: pytest.approx(0.03)}


def test_tenors_are_interpolated_per_date_and_index():
    """Each date and index uses only its own expiries."""
    by_expiry = pd.concat(
        [
            expiries([(100, 0.01), (465, 0.01)], index="SPX"),
            expiries([(100, 0.04), (465, 0.04)], index="DJX"),
            expiries([(100, 0.02), (465, 0.02)], date="2010-06-16", index="SPX"),
        ]
    )
    out = cbr.interpolate_tenors(by_expiry, tenors_m=(6,))
    assert list(out.columns) == ["date", "index", "tenor_m", "rate"]
    assert sorted(out["rate"].round(10)) == [0.01, 0.02, 0.04]


def test_quote_rule_keeps_an_ask_of_exactly_one_and_a_half_times_the_bid():
    """The rule's boundary: ask = 1.5 bid passes, on either leg; a cent more fails."""
    pairs = chain_at(R_TRUE, strikes=np.arange(3000.0, 3800.0, 100.0))  # 8 strikes
    pairs[["call_bid", "put_bid"]] = 2.0
    pairs[["call_ask", "put_ask"]] = 3.0
    pairs.loc[1, "call_ask"] = 3.01
    pairs.loc[2, "put_ask"] = 3.01
    kept = cbr.quote_rule(pairs)
    assert sorted(kept["strike"]) == [3000.0, 3300.0, 3400.0, 3500.0, 3600.0, 3700.0]


def test_quote_rule_reapplies_the_depth_filter():
    """An expiry left with fewer than MIN_STRIKES strikes is dropped whole."""
    pairs = chain_at(R_TRUE, strikes=np.arange(3000.0, 3600.0, 100.0))  # 6 strikes
    pairs[["call_bid", "put_bid"]] = 2.0
    pairs[["call_ask", "put_ask"]] = 2.5
    assert len(cbr.quote_rule(pairs)) == 6
    pairs.loc[[0, 1], "call_ask"] = 4.0  # 4 strikes left, below MIN_STRIKES = 5
    assert cbr.quote_rule(pairs).empty


def test_main_writes_the_data_contracts(tmp_path):
    """End to end on the synthetic chain: three files, the contract columns, 3%.

    The chain's expiries are 60, 182, 365 and 730 days, so 3m, 6m, 12m and 18m
    are bracketed and 30m (912.5 days) is not.
    """
    make_synthetic_pairs().to_parquet(tmp_path / cbr.CLEAN_OPTION_PAIRS, index=False)
    cbr.main(tmp_path)

    by_expiry = pd.read_parquet(tmp_path / cbr.BOX_RATES_BY_EXPIRY)
    assert list(by_expiry.columns) == cbr.COLUMNS
    assert not by_expiry.duplicated(["date", "index", "exdate"]).any()
    for name in (cbr.BOX_RATES_FIXED_TENOR, cbr.BOX_RATES_FIXED_TENOR_QUOTE_RULE):
        fixed = pd.read_parquet(tmp_path / name)
        assert list(fixed.columns) == ["date", "index", "tenor_m", "rate"]
        assert sorted(fixed["tenor_m"]) == [3, 6, 12, 18]
        assert np.allclose(fixed["rate"], R_TRUE, rtol=0, atol=TOL_EXACT)
