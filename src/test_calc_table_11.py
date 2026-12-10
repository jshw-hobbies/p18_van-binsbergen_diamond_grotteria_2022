"""Tests for the Table 11 summary: sample split, moments and the LaTeX table."""

import pandas as pd

from calc_tables import table_11_summary, table_11_tex


def make_spreads(dates, values, spread="six_month"):
    """A ``treasury_spreads`` frame: date, spread and value_bp."""
    return pd.DataFrame(
        {"date": pd.to_datetime(dates), "spread": spread, "value_bp": values}
    )


def test_summary_splits_the_samples_at_the_end_of_2018():
    data = make_spreads(["2018-12-31", "2019-01-02", "2019-01-03"], [1.0, 2.0, 4.0])
    table = table_11_summary(data).set_index("sample")
    assert table["days"].to_dict() == {
        "2004--2018": 1,
        "2019--2025": 2,
        "Full sample": 3,
    }
    assert table.loc["2019--2025", "mean_bp"] == 3.0


def test_summary_moments_of_the_full_sample():
    data = make_spreads(["2010-01-04", "2010-01-05", "2010-01-06"], [1.0, 2.0, 6.0])
    full = table_11_summary(data).set_index("sample").loc["Full sample"]
    assert full["mean_bp"] == 3.0
    assert full["median_bp"] == 2.0
    assert abs(full["std_bp"] - 14**0.5 / 2**0.5) < 1e-12


def test_summary_ignores_other_spreads_and_sorts_by_date():
    six = make_spreads(["2010-01-05", "2010-01-04"], [10.0, 20.0])
    other = make_spreads(["2010-01-04"], [999.0], spread="on_the_run")
    table = table_11_summary(pd.concat([other, six])).set_index("sample")
    assert table.loc["Full sample", "days"] == 2
    assert table.loc["Full sample", "mean_bp"] == 15.0


def test_tex_has_thousands_separators_and_one_decimal():
    table = pd.DataFrame(
        {
            "sample": ["Full sample"],
            "days": [4934],
            "mean_bp": [2.38],
            "median_bp": [2.91],
            "std_bp": [7.54],
        }
    )
    tex = table_11_tex(table)
    assert r"Full sample & 4{,}934 & 2.4 & 2.9 & 7.5 \\" in tex
    assert tex.startswith(r"\begin{tabular}{lrrrr}")
    assert tex.endswith("\\end{tabular}\n")
