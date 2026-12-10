"""Tests for the Table 11 builder: our spreads beside the paper's five rows."""

import pandas as pd
import pytest

import paper_values as pv
from calc_tables import (
    TABLE_11_LABELS,
    TABLE_11_OURS,
    build_table_11,
    table_11_rows,
    table_11_stats,
    table_11_tex,
)

SAMPLE = ("2010-01-01", "2010-12-31")


def make_spreads(dates, values, spread="six_month"):
    """A ``treasury_spreads`` frame: date, spread and value_bp."""
    return pd.DataFrame(
        {"date": pd.to_datetime(dates), "spread": spread, "value_bp": values}
    )


def test_stats_are_the_mean_and_std_inside_the_sample():
    data = make_spreads(
        ["2009-12-31", "2010-01-04", "2010-01-05", "2010-01-06", "2011-01-03"],
        [100.0, 1.0, 2.0, 6.0, 100.0],
    )
    got = table_11_stats(data, SAMPLE)["six_month_spread"]
    assert got["mean"] == pytest.approx(3.0)
    assert got["std"] == pytest.approx(7**0.5)


def test_stats_include_both_ends_of_the_sample():
    data = make_spreads(["2010-01-01", "2010-12-31", "2011-01-01"], [2.0, 4.0, 100.0])
    got = table_11_stats(data, SAMPLE)["six_month_spread"]
    assert got["mean"] == pytest.approx(3.0)


def test_stats_use_the_six_month_spread_only():
    six = make_spreads(["2010-01-04", "2010-01-05"], [10.0, 20.0])
    other = make_spreads(["2010-01-04"], [999.0], spread="strip")
    got = table_11_stats(pd.concat([other, six]), SAMPLE)
    assert set(got) == {"six_month_spread"}
    assert got["six_month_spread"]["mean"] == pytest.approx(15.0)


def test_stats_are_nan_when_the_sample_has_no_data():
    data = make_spreads(["2015-01-05"], [1.0])
    got = table_11_stats(data, SAMPLE)["six_month_spread"]
    assert pd.isna(got["mean"])
    assert pd.isna(got["std"])


def test_rows_are_decimals_in_the_standard_layout():
    rows = table_11_rows({"six_month_spread": {"mean": 5.0, "std": 2.0}})
    assert list(rows.columns) == ["row", "tenor_m", "stat", "value"]
    got = rows.set_index(["row", "tenor_m", "stat"])["value"]
    assert got[("six_month_spread", 6, "mean")] == pytest.approx(0.0005)
    assert got[("six_month_spread", 6, "std")] == pytest.approx(0.0002)


def test_rows_we_do_not_build_get_no_row():
    rows = table_11_rows({"six_month_spread": {"mean": 5.0, "std": 2.0}})
    assert set(rows["row"]) == {"six_month_spread"}


def test_every_paper_row_has_a_label():
    assert {row for row, _ in pv.TABLES[11]["rows"]} <= set(TABLE_11_LABELS)


def test_tex_shows_the_paper_beside_ours_and_na_for_unbuilt_rows():
    paper = {"six_month_spread": (6.0, 7.0), "strip_spread": (3.0, 8.0)}
    ours = {"six_month_spread": {"mean": 3.5, "std": 6.5}}
    update = {"six_month_spread": {"mean": -0.04, "std": 8.8}}
    tex = table_11_tex(ours, paper, update)
    assert tex.startswith(r"\begin{tabular}{lrrrrrr}")
    row = r"6 month spread & $3.50$ & $6.00$ & $-0.04$ & $6.50$ & $7.00$ & $8.80$ \\"
    assert row in tex
    assert r"STRIP spread & n/a & $3.00$ & n/a & n/a & $8.00$ & n/a \\" in tex
    assert tex.endswith("\\end{tabular}\n")


def test_build_writes_the_parquet_and_the_tex(tmp_path):
    dates = pd.bdate_range("2018-12-26", "2019-01-08")
    data = make_spreads(dates, 4.0)
    data.to_parquet(tmp_path / "treasury_spreads.parquet", index=False)
    build_table_11(data_dir=tmp_path, tables_dir=tmp_path / "out")
    ours = pd.read_parquet(tmp_path / "out" / "table_11.parquet")
    ours = ours.set_index(["row", "tenor_m", "stat"])["value"]
    assert ours[("six_month_spread", 6, "mean")] == pytest.approx(4e-4)
    assert ours[("six_month_spread", 6, "std")] == pytest.approx(0.0)
    tex = (tmp_path / "out" / "table_11.tex").read_text(encoding="utf-8")
    for label in TABLE_11_LABELS.values():
        assert label in tex
    paper_mean = pv.TABLES[11]["rows"][("six_month_spread", 6)][0]
    assert f"${paper_mean:.2f}$" in tex
    unbuilt = len(pv.TABLES[11]["rows"]) - len(TABLE_11_OURS)
    assert tex.count("n/a") == 4 * unbuilt
