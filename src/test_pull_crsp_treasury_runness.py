"""Tests for with_issue_info and calc_runness on synthetic quotes."""

import pandas as pd
import pytest

from pull_crsp_treasury import calc_runness, with_issue_info


def issues():
    return pd.DataFrame(
        {
            "kytreasno": [1, 2, 3],
            "kycrspid": ["a", "b", "c"],
            "tdatdt": pd.to_datetime(["2020-02-15", "2020-05-15", "2019-11-15"]),
            "tmatdt": pd.to_datetime(["2030-02-15", "2030-05-15", "2029-11-15"]),
            "itype": [2, 2, 2],
        }
    )


def daily(day):
    return pd.DataFrame(
        {
            "kytreasno": [1, 2, 3],
            "kycrspid": ["a", "b", "c"],
            "caldt": pd.to_datetime([day] * 3),
            "tdbid": [99.0, 100.0, 98.0],
            "tdask": [99.5, 100.5, 98.5],
            "tdaccint": [0.5, 0.25, 1.0],
        }
    )


def test_with_issue_info_adds_the_dirty_price_and_the_original_maturity():
    out = with_issue_info(daily("2020-06-01"), issues())
    assert list(out["price"]) == pytest.approx([99.75, 100.5, 99.25])  # mid + accrued
    assert list(out["original_maturity"]) == [10.0, 10.0, 10.0]


def test_with_issue_info_drops_quotes_without_an_issue():
    d = daily("2020-06-01")
    d.loc[0, "kytreasno"] = 99
    assert len(with_issue_info(d, issues())) == 2


def test_calc_runness_ranks_the_newest_issue_as_on_the_run():
    out = calc_runness(with_issue_info(daily("2020-06-01"), issues()))
    by_issue = out.set_index("kytreasno")["run"]
    assert by_issue[2] == 0  # dated 2020-05-15: the newest 10-year: on-the-run
    assert by_issue[1] == 1  # dated 2020-02-15: first off-the-run
    assert by_issue[3] == 2  # dated 2019-11-15: second off-the-run


def test_calc_runness_ranks_each_day_separately_and_leaves_the_input_alone():
    both = pd.concat([daily("2020-06-01"), daily("2020-06-02")], ignore_index=True)
    data = with_issue_info(both, issues())
    before = data.copy()
    out = calc_runness(data)
    assert sorted(out.groupby("caldt")["run"].apply(list).iloc[0]) == [0, 1, 2]
    assert sorted(out.groupby("caldt")["run"].apply(list).iloc[1]) == [0, 1, 2]
    assert "run" not in data.columns
    pd.testing.assert_frame_equal(data, before)


def test_calc_runness_ignores_quotes_before_1980():
    d = daily("1975-06-01")
    i = issues()
    i["tdatdt"] = pd.to_datetime(["1970-02-15", "1970-05-15", "1969-11-15"])
    i["tmatdt"] = pd.to_datetime(["1980-02-15", "1980-05-15", "1979-11-15"])
    out = calc_runness(with_issue_info(d, i))
    assert list(out["run"]) == [0, 0, 0]
