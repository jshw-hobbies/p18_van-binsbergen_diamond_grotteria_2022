"""Tests for calc_tables on synthetic inputs: domain A's tables and exhibits."""

import numpy as np
import pandas as pd
import pytest

import calc_tables as ct
import paper_values as pv


def box_frame(rates_by_index, dates, tenors=(6, 12, 18)):
    """A ``box_rates_fixed_tenor`` frame; ``rates_by_index[index]`` has one per date."""
    rows = [
        (pd.Timestamp(date), index, tenor_m, rate)
        for index, rates in rates_by_index.items()
        for date, rate in zip(dates, rates)
        for tenor_m in tenors
    ]
    return pd.DataFrame(rows, columns=["date", "index", "tenor_m", "rate"])


DATES = pd.bdate_range("2010-01-04", periods=6)
ALTERNATING = [0.001, 0.003, 0.001, 0.003, 0.001, 0.003]


def test_ar1_is_the_lag_regression_slope():
    """An alternating series has slope -1; too short or constant gives NaN."""
    assert ct.ar1(pd.Series([1.0, -1.0, 1.0, -1.0, 1.0])) == pytest.approx(-1.0)
    assert np.isnan(ct.ar1(pd.Series([1.0, 2.0])))
    assert np.isnan(ct.ar1(pd.Series([1.0, 1.0, 1.0, 1.0])))


def test_a_difference_uses_only_the_dates_both_series_have():
    """DJX minus SPX exists on the two dates they share, and nowhere else."""
    box = pd.concat(
        [
            box_frame({"SPX": [0.01, 0.01, 0.01]}, DATES[:3]),
            box_frame({"DJX": [0.02, 0.02, 0.02]}, DATES[1:4]),
        ]
    )
    diff = ct.series("box_djx_minus_box_spx", 12, box, None)
    assert list(diff.index) == list(DATES[1:3])
    assert np.allclose(diff, 0.01)


def test_table_4_on_a_synthetic_gap():
    """DJX = SPX + 10bp or 30bp, alternating: mean 20bp, AR(1) -1, the paper's rows.

    A huge gap after the paper's sample (2020) must not enter the replication
    numbers.
    """
    spx = [0.02] * len(DATES)
    djx = [s + a for s, a in zip(spx, ALTERNATING)]
    box = pd.concat(
        [
            box_frame({"SPX": spx, "DJX": djx}, DATES),
            box_frame({"SPX": [0.02], "DJX": [0.50]}, ["2020-03-02"]),
        ]
    )
    out = ct.summarize(4, box, None).set_index(["row", "tenor_m", "stat"])["value"]
    expected_keys = {
        (r["row"], r["tenor_m"], r["stat"]) for r in pv.records() if r["table"] == 4
    }
    assert set(out.index) == expected_keys
    for tenor_m in (6, 12, 18):
        key = ("box_djx_minus_box_spx", tenor_m)
        assert out[(*key, "mean")] == pytest.approx(0.002)
        assert out[(*key, "std")] == pytest.approx(np.std(ALTERNATING, ddof=1))
        assert out[(*key, "ar1")] == pytest.approx(-1.0)
    update = ct.summarize(4, box, None, sample="update")
    assert update["value"][update["stat"] == "mean"].tolist() == pytest.approx(
        [0.48] * 3
    )


def test_table_4_files_are_what_the_replication_tests_read(tmp_path):
    """The parquet has one value per (row, tenor_m, stat); the tex has all three."""
    spx = [0.02] * len(DATES)
    djx = [s + a for s, a in zip(spx, ALTERNATING)]
    box = box_frame({"SPX": spx, "DJX": djx}, DATES)
    ct.write_paper_table(4, box, None, 5, tables_dir=tmp_path)

    table = pd.read_parquet(tmp_path / "table_4.parquet")
    assert list(table.columns) == ct.TABLE_COLUMNS
    assert not table.duplicated(["row", "tenor_m", "stat"]).any()
    tex = (tmp_path / "table_4.tex").read_text(encoding="utf-8")
    assert tex.startswith(r"\begin{tabular}") and r"\bottomrule" in tex
    assert "$0.00200$" in tex  # ours
    assert "$0.00046$" in tex  # the paper's 6-month mean
    assert "n/a" in tex  # no update-sample data in this fixture


def test_table_1_follows_paper_values_and_a_missing_benchmark_gives_no_rows():
    """Without the Bloomberg OIS export, the OIS rows are absent and print n/a."""
    box = box_frame({"SPX": [0.020] * len(DATES)}, DATES)
    benchmarks = pd.concat(
        [
            box_frame({"gsw": [0.016] * len(DATES)}, DATES),
            box_frame({"libor_om": [0.021] * len(DATES)}, DATES),
        ]
    ).rename(columns={"index": "source"})
    out = ct.summarize(1, box, benchmarks).set_index(["row", "tenor_m", "stat"])[
        "value"
    ]
    assert out[("box_spx_minus_gsw", 6, "mean")] == pytest.approx(0.004)
    assert out[("libor_minus_box_spx", 12, "mean")] == pytest.approx(0.001)
    rows = set(out.index.get_level_values("row"))
    assert "ois" not in rows and "box_spx_minus_ois" not in rows
    paper = {r for r, _ in pv.TABLE_1["rows"]}
    assert rows == paper - {"ois", "box_spx_minus_ois"}

    tex = ct.comparison_tex(1, box, benchmarks, 4)
    assert r"Option implied SPX $-$ OIS & n/a & $0.0035$ & n/a" in tex


def _with_table_2(monkeypatch):
    """Register TABLE_2's rows with synthetic paper values, typed in or not."""
    rows = {key: (0.0150, 0.0170) for key in pv.TABLE_2["rows"]}
    monkeypatch.setitem(pv.TABLES, 2, dict(pv.TABLE_2, rows=rows))


def test_table_2_without_bloomberg_has_box_and_gsw_and_prints_n_a(monkeypatch):
    """3-month rows; OIS and GC repo have no data without Bloomberg, so print n/a."""
    _with_table_2(monkeypatch)
    box = box_frame({"SPX": [0.020] * len(DATES)}, DATES, tenors=(3,))
    benchmarks = box_frame({"gsw": [0.016] * len(DATES)}, DATES, tenors=(3,))
    benchmarks = benchmarks.rename(columns={"index": "source"})
    out = ct.summarize(2, box, benchmarks).set_index(["row", "tenor_m", "stat"])[
        "value"
    ]
    assert out[("box_spx", 3, "mean")] == pytest.approx(0.020)
    assert out[("gsw", 3, "mean")] == pytest.approx(0.016)
    assert set(out.index.get_level_values("row")) == {"box_spx", "gsw"}

    tex = ct.comparison_tex(2, box, benchmarks, 4)
    assert r"OIS & n/a & $0.0150$ & n/a" in tex
    assert r"GC repo & n/a & $0.0150$ & n/a" in tex


def test_table_2_reads_a_gc_repo_export_when_there_is_one(monkeypatch):
    """With a ``gc_repo`` series in benchmark_rates, its row is filled in."""
    _with_table_2(monkeypatch)
    box = box_frame({"SPX": [0.020] * len(DATES)}, DATES, tenors=(3,))
    benchmarks = box_frame(
        {"gsw": [0.016] * len(DATES), "gc_repo": [0.017] * len(DATES)},
        DATES,
        tenors=(3,),
    ).rename(columns={"index": "source"})
    out = ct.summarize(2, box, benchmarks).set_index(["row", "tenor_m", "stat"])[
        "value"
    ]
    assert out[("gc_repo", 3, "mean")] == pytest.approx(0.017)


def test_build_table_2_asks_for_the_paper_values_first(monkeypatch, tmp_path):
    """Until TABLE_2 is in TABLES, the builder says what to do instead of a KeyError."""
    monkeypatch.delitem(pv.TABLES, 2, raising=False)
    with pytest.raises(RuntimeError, match="paper values"):
        ct.build_table_2(tmp_path, tmp_path)


def test_table_1_adds_the_futures_ois_rows_untested_with_no_paper_value():
    """zq_implied gives Table 1 its own OIS rows; the Paper column reads n/a."""
    box = box_frame({"SPX": [0.020] * len(DATES)}, DATES)
    benchmarks = pd.concat(
        [
            box_frame({"gsw": [0.016] * len(DATES)}, DATES),
            box_frame({"zq_implied": [0.017] * len(DATES)}, DATES),
        ]
    ).rename(columns={"index": "source"})
    out = ct.summarize(1, box, benchmarks).set_index(["row", "tenor_m", "stat"])[
        "value"
    ]
    assert out[("ois_zq", 6, "mean")] == pytest.approx(0.017)
    assert out[("box_spx_minus_ois_zq", 18, "mean")] == pytest.approx(0.003)
    assert ("ois_zq", 6) not in pv.TABLE_1["rows"]  # ours only: never tested

    tex = ct.comparison_tex(1, box, benchmarks, 4)
    assert r"OIS, fed funds futures (2010--) & $0.0170$ & n/a" in tex


def test_a_benchmark_level_uses_only_the_box_rate_dates():
    """GSW has an extra date with no box rate, at 9%: it must not enter the mean."""
    box = box_frame({"SPX": [0.020] * 3}, DATES[:3])
    benchmarks = box_frame({"gsw": [0.016] * 3 + [0.09]}, DATES[:4]).rename(
        columns={"index": "source"}
    )
    out = ct.summarize(1, box, benchmarks).set_index(["row", "tenor_m", "stat"])[
        "value"
    ]
    assert out[("gsw", 6, "mean")] == pytest.approx(0.016)
    assert out[("box_spx_minus_gsw", 6, "mean")] == pytest.approx(0.004)


def test_table_3_uses_the_djx_box_rates():
    """Table 3's rows are paper_values.py's, built from DJX and GSW."""
    box = box_frame({"DJX": [0.019] * len(DATES), "SPX": [0.5] * len(DATES)}, DATES)
    benchmarks = box_frame({"gsw": [0.015] * len(DATES)}, DATES).rename(
        columns={"index": "source"}
    )
    out = ct.summarize(3, box, benchmarks).set_index(["row", "tenor_m", "stat"])[
        "value"
    ]
    rows = set(zip(out.index.get_level_values(0), out.index.get_level_values(1)))
    assert rows == set(pv.TABLE_3["rows"])
    assert out[("box_djx_minus_gsw", 18, "mean")] == pytest.approx(0.004)


def test_funnel_tex_shows_counts_and_the_share_kept():
    """Counts with LaTeX thousands separators, the share kept, and a total line."""
    funnel = pd.DataFrame(
        {
            "index": ["SPX", "SPX", "DJX", "DJX"],
            "filter": ["F0 a", "F1 b"] * 2,
            "rows_in": [4000, 2000, 1000, 1000],
            "rows_out": [2000, 1000, 1000, 500],
        }
    )
    tex = ct.funnel_tex(funnel)
    assert r"F0 a & 4{,}000 & 2{,}000 & 50.0\% & 1{,}000 & 1{,}000 & 100.0\%" in tex
    assert r"All filters & 4{,}000 & 1{,}000 & 25.0\% & 1{,}000 & 500 & 50.0\%" in tex


def test_r2_coverage_counts_days_with_an_interpolated_tenor():
    """Two SPX days in 2010, an 18-month rate on one of them: 50% coverage."""
    days = pd.to_datetime(["2010-03-01", "2010-03-02"])
    by_expiry = pd.DataFrame(
        {
            "date": days,
            "index": "SPX",
            "r2_ols": [0.999999, 0.999997],
            "n_strikes": [40, 60],
            "se_ols": [0.0001, 0.0003],
        }
    )
    fixed = pd.DataFrame(
        {"date": days[:1], "index": "SPX", "tenor_m": [18], "rate": [0.02]}
    )
    row = ct.r2_coverage(by_expiry, fixed).loc[("SPX", 2010)]
    assert row["n_days"] == 2
    assert row["one_minus_r2"] == pytest.approx(2.0)
    assert row["n_strikes"] == 50
    assert row["se_bp"] == pytest.approx(2.0)
    assert row["cov_18m"] == pytest.approx(50.0)
    tex = ct.r2_coverage_tex(ct.r2_coverage(by_expiry, fixed), tenors=(18,))
    assert "2010 & $2.00$ & $50$ & $2.00$ & $50$" in tex


def test_main_rejects_an_unknown_table():
    with pytest.raises(SystemExit):
        ct.main(["table_99"])


## Table 7 (domain D) ---------------------------------------------------------


def table7_inputs(n=400, seed=0, betas=(0.0003, 0.0002, 0.0, 0.0001), const=0.002):
    """Synthetic box rates and bid-ask spreads with a known Table 7 regression.

    Each day's four spreads are drawn at random; the DJX - SPX 12-month gap is
    ``const + sum(beta * ln(spread)) + noise``. SPX sits at 2% throughout, so
    DJX = 2% + gap. The dates straddle 2019, so both samples have data.
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2018-03-01", periods=n)
    spreads = np.exp(rng.normal(np.log(0.05), 0.4, size=(n, 4)))
    gap = const + np.log(spreads) @ np.array(betas) + rng.normal(0, 1e-5, n)
    box = pd.concat(
        [
            box_frame({"SPX": np.full(n, 0.02)}, dates, tenors=(12,)),
            box_frame({"DJX": 0.02 + gap}, dates, tenors=(12,)),
        ]
    )
    keys = list(ct.T7_REGRESSORS.values())
    bidask = pd.DataFrame(
        [
            (date, index, cp, spreads[i, j])
            for i, date in enumerate(dates)
            for j, (index, cp) in enumerate(keys)
        ],
        columns=["date", "index", "cp", "med_rel_spread"],
    )
    return box, bidask


def test_table7_regression_recovers_planted_coefficients():
    """With little noise, OLS finds the constant and betas we planted, R² near 1.

    The constant gets a looser check: the log spreads sit near ln(0.05) = -3,
    far from 0, so the constant is estimated less precisely than the slopes.
    """
    betas = (0.0003, 0.0002, 0.0, 0.0001)
    box, bidask = table7_inputs(betas=betas)
    result = ct.table7_regression(ct.table7_frame(box, bidask))
    assert result["coef"]["const"] == pytest.approx(0.002, abs=5e-5)
    for name, beta in zip(ct.T7_REGRESSORS, betas):
        assert result["coef"][name] == pytest.approx(beta, abs=1e-5)
    assert result["r2"] > 0.99
    assert result["n_obs"] == 400


def test_table7_frame_drops_dates_missing_a_spread_or_with_a_zero_spread():
    """A date enters only with the gap and all four positive spreads."""
    box, bidask = table7_inputs(n=10)
    dates = sorted(bidask["date"].unique())
    no_put = (bidask["date"] == dates[0]) & (bidask["cp"] == "P")
    bidask = bidask[~(no_put & (bidask["index"] == "DJX"))].copy()
    zero = (bidask["date"] == dates[1]) & (bidask["index"] == "SPX")
    bidask.loc[zero, "med_rel_spread"] = 0.0
    box = box[box["date"] != dates[2]]  # no gap on the third date
    df = ct.table7_frame(box, bidask)
    assert list(df.index) == dates[3:]
    assert list(df.columns) == ["gap", *ct.T7_REGRESSORS]


def test_newey_west_lags_rule():
    """floor(4 (T/100)^(2/9)): 4 lags at T = 100, 8 at T = 3,000."""
    assert ct.newey_west_lags(100) == 4
    assert ct.newey_west_lags(3000) == 8


def test_table_7_files_are_what_the_replication_tests_read(tmp_path):
    """table_7.parquet has every stat paper_values lists, over 2004-2018 only."""
    box, bidask = table7_inputs()
    ct.write_table_7(box, bidask, tmp_path)
    ours = pd.read_parquet(tmp_path / "table_7.parquet")
    assert list(ours.columns) == ct.TABLE_COLUMNS
    assert set(ours["stat"]) == set(pv.TABLES[7]["rows"])
    assert set(ours["row"]) == {"box_djx_minus_box_spx"}
    assert set(ours["tenor_m"]) == {12}
    tex = (tmp_path / "table_7.tex").read_text(encoding="utf-8")
    assert r"\begin{tabular}" in tex and "Constant" in tex and "$R^2$" in tex
    assert "n/a" not in tex  # both samples have data, and the paper column is typed


def test_table_7_uses_only_the_replication_sample():
    """The parquet's R² changes if we add noise after 2018, but not before."""
    box, bidask = table7_inputs()
    base = ct.table7_numbers(
        ct.table7_regression(
            ct.table7_frame(box, bidask).loc[: ct.REPLICATION_END]
        )
    )
    noisy = box.copy()
    late = (noisy["index"] == "DJX") & (noisy["date"] > ct.REPLICATION_END)
    noisy.loc[late, "rate"] += np.random.default_rng(1).normal(0, 0.01, late.sum())
    df = ct.table7_frame(noisy, bidask)
    same = ct.table7_numbers(
        ct.table7_regression(df.loc[ct.clip(df["gap"], "replication").index])
    )
    pd.testing.assert_frame_equal(base, same)


## The extension (domain D) ---------------------------------------------------


def executable_by_expiry(dates, widths=(0.1, 0.2), spread=0.002):
    """Synthetic ``box_executable_by_expiry``: expiries at 6 and 18 months.

    Mid is 2% at 6 months and 3% at 18, so the 12-month mid is 2.5% by linear
    interpolation. Lending sits ``spread`` below the mid and borrowing
    ``spread`` above, at every expiry.
    """
    rows = []
    for date in dates:
        for days, mid in ((182, 0.02), (548, 0.03)):
            for width in widths:
                for index in ("SPX", "DJX"):
                    rows.append(
                        {
                            "date": pd.Timestamp(date),
                            "index": index,
                            "exdate": pd.Timestamp(date) + pd.Timedelta(days=days),
                            "min_rel_width": width,
                            "days": days,
                            "ttm": days / 365,
                            "rate_mid": mid,
                            "rate_lend": mid - spread,
                            "rate_borrow": mid + spread,
                            "n_pairs": 10,
                        }
                    )
    return pd.DataFrame(rows)


def test_executable_fixed_tenor_interpolates_each_leg():
    """12-month mid 2.5%, lend 2.3%, borrow 2.7% on every date, index and width."""
    fixed = ct.executable_fixed_tenor(executable_by_expiry(DATES[:3]))
    assert len(fixed) == 3 * 2 * 2
    assert np.allclose(fixed["mid"], 0.025, atol=1e-4)
    assert np.allclose(fixed["mid"] - fixed["lend"], 0.002)
    assert np.allclose(fixed["borrow"] - fixed["mid"], 0.002)


def test_executable_fixed_tenor_needs_all_three_legs():
    """A date whose 12-month borrowing rate is missing drops out entirely."""
    by_expiry = executable_by_expiry(DATES[:2])
    first = by_expiry["date"] == DATES[0]
    by_expiry.loc[first, "rate_borrow"] = np.nan
    fixed = ct.executable_fixed_tenor(by_expiry)
    assert set(fixed["date"]) == {DATES[1]}


def test_extension_files(tmp_path):
    """The summary is 20bp, 20bp and 40bp by construction; the files are written."""
    dates = list(DATES[:3]) + list(pd.bdate_range("2020-01-02", periods=2))
    chart = tmp_path / "chart.html"
    ct.write_extension(executable_by_expiry(dates), None, tmp_path, chart)
    fixed = ct.executable_fixed_tenor(executable_by_expiry(dates))
    summary = ct.extension_summary(fixed)
    assert np.allclose(summary["mid_minus_lend"], 20)
    assert np.allclose(summary["borrow_minus_lend"], 40)
    assert set(summary["sample"]) == {"replication", "update"}
    tex = (tmp_path / "extension.tex").read_text(encoding="utf-8")
    assert r"\begin{tabular}" in tex and r"20\%" in tex and "n/a" not in tex
    assert chart.exists() and "plotly" in chart.read_text(encoding="utf-8")


def test_extension_against_treasury(tmp_path):
    """GSW at 2.4%: mid is 10bp above it, lend 10bp below, on every day.

    So the convenience yield on mids (10bp) does not survive buying at the asks
    (-10bp), and the lending rate is above the Treasury on no day.
    """
    dates = list(DATES[:3]) + list(pd.bdate_range("2020-01-02", periods=2))
    by_expiry = executable_by_expiry(dates, spread=0.002)
    gsw = box_frame({"gsw": [0.024] * len(dates)}, dates, tenors=(12,)).rename(
        columns={"index": "source"}
    )
    fixed = ct.with_treasury(ct.executable_fixed_tenor(by_expiry), gsw)
    summary = ct.treasury_summary(fixed)
    assert np.allclose(summary["mid_minus_gsw"], 10, atol=0.5)
    assert np.allclose(summary["lend_minus_gsw"], -10, atol=0.5)
    assert (summary["lend_above_pct"] == 0).all()

    chart = tmp_path / "chart.html"
    ct.write_extension(by_expiry, gsw, tmp_path, chart)
    tex = (tmp_path / "extension_vs_treasury.tex").read_text(encoding="utf-8")
    assert "Lend $-$ GSW" in tex and "n/a" not in tex
    assert "Treasury (GSW)" in chart.read_text(encoding="utf-8")


def test_extension_keeps_only_days_with_a_treasury_yield():
    """A day with no GSW yield drops out of the Treasury comparison."""
    by_expiry = executable_by_expiry(DATES[:3])
    gsw = box_frame({"gsw": [0.024] * 2}, DATES[:2], tenors=(12,)).rename(
        columns={"index": "source"}
    )
    fixed = ct.with_treasury(ct.executable_fixed_tenor(by_expiry), gsw)
    assert set(fixed["date"]) == set(DATES[:2])


def test_clip_takes_a_sample_name_or_dates():
    """A named sample and an explicit (start, end) pair give the same cut."""
    s = pd.Series(1.0, index=pd.to_datetime(["2003-12-31", "2004-01-02", "2019-01-02"]))
    assert list(ct.clip(s, "replication").index) == [pd.Timestamp("2004-01-02")]
    assert list(ct.clip(s, ("2004-01-01", "2018-12-31")).index) == [
        pd.Timestamp("2004-01-02")
    ]


def test_quote_rule_comparison_on_shared_days():
    """The rule's rates are 2bp higher on 2 of the main 4 days: +2bp, 50% kept."""
    main = box_frame({"SPX": [0.02] * 4, "DJX": [0.02] * 4}, DATES[:4])
    robust = box_frame({"SPX": [0.0202] * 2, "DJX": [0.0202] * 2}, DATES[:2])
    table = ct.quote_rule_comparison(main, robust, tenors=(12,))
    row = table[(table["sample"] == "replication") & (table["index"] == "SPX")].iloc[0]
    assert row["diff_bp"] == pytest.approx(2.0)
    assert row["days_pct"] == pytest.approx(50.0)
    assert row["mean_a"] == pytest.approx(0.02) and row["mean_b"] == pytest.approx(
        0.0202
    )
    tex = ct.quote_rule_tex(table)
    assert r"\textit{2004--2018}" in tex and r"\textit{2019--2025}" in tex
    assert "SPX & 12m & $2.00$ & $2.02$ & $2.00$" in tex


def test_box_vs_zerocd_splits_the_periods():
    """Box 10bp above the zero curve in 2005, 50bp above in 2010."""
    dates = pd.to_datetime(["2005-03-01", "2005-03-02", "2010-03-01", "2010-03-02"])
    box = box_frame({"SPX": [0.031, 0.031, 0.015, 0.015]}, dates)
    zero = box_frame({"libor_om": [0.030, 0.030, 0.010, 0.010]}, dates).rename(
        columns={"index": "source"}
    )
    table = ct.box_vs_zerocd(box, zero, tenors=(6,)).set_index("period")
    assert table.loc[[ct.ZEROCD_PERIODS[0]], "diff_bp"].iloc[0] == pytest.approx(10.0)
    assert table.loc[[ct.ZEROCD_PERIODS[1]], "diff_bp"].iloc[0] == pytest.approx(50.0)
    tex = ct.box_vs_zerocd_tex(ct.box_vs_zerocd(box, zero, tenors=(6,)))
    assert "2004--2007 & 6m & $3.10$ & $3.00$ & $10.00$" in tex


def test_gsw_vs_cmt_is_gsw_minus_cmt_by_sample_and_tenor():
    """GSW 20bp above CMT in 2010 and 5bp below in 2020; days only where both exist."""
    dates = pd.to_datetime(["2010-03-01", "2010-03-02", "2020-03-02", "2020-03-03"])
    bench = pd.concat(
        [
            box_frame({"gsw": [0.012, 0.012, 0.010, 0.010]}, dates, tenors=(3,)),
            box_frame({"cmt": [0.010, 0.010, 0.0105, 0.0105]}, dates, tenors=(3,)),
            box_frame({"cmt": [0.02]}, pd.to_datetime(["2010-03-03"]), tenors=(3,)),
        ]
    ).rename(columns={"index": "source"})
    table = ct.gsw_vs_cmt(bench, tenors=(3,)).set_index("sample")
    assert table.loc["replication", "diff_bp"] == pytest.approx(20.0)
    assert table.loc["update", "diff_bp"] == pytest.approx(-5.0)
    assert table.loc["update", "max_abs_bp"] == pytest.approx(5.0)
    assert table.loc["replication", "n_both"] == 2  # the CMT-only day is left out

    tex = ct.gsw_vs_cmt_tex(ct.gsw_vs_cmt(bench, tenors=(3,)))
    assert "2004--2018 & 3m & $1.20$ & $1.00$ & $20.0$" in tex
    assert "2019--2025 & 3m & $1.00$ & $1.05$ & $-5.0$" in tex


def test_gsw_vs_cmt_prints_n_a_for_a_tenor_with_no_data():
    """A tenor with no CMT rows gives n/a, not an error."""
    bench = box_frame({"gsw": [0.01] * len(DATES)}, DATES, tenors=(3,)).rename(
        columns={"index": "source"}
    )
    tex = ct.gsw_vs_cmt_tex(ct.gsw_vs_cmt(bench, tenors=(3,)))
    assert "& 3m & n/a & n/a & n/a" in tex
