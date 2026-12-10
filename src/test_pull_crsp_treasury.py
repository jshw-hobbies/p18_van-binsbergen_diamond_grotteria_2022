"""Tests for pull_crsp_treasury with a fake WRDS connection. No network, no login."""

import sys
import types

import pandas as pd
import pytest

from pull_crsp_treasury import (
    assert_not_too_big,
    choose_itypes,
    daily_query,
    issue_query,
    itype_list,
    pull_crsp_treasury,
    summary_query,
)


def summary(rows):
    return pd.DataFrame(rows, columns=["itype", "n_issues", "max_days"])


NORMAL = summary([(1, 90, 10950), (2, 500, 3650), (4, 800, 371), (11, 60, 9000)])


def test_itype_list_takes_integers_only():
    assert itype_list((1, 2, 4)) == "(1, 2, 4)"
    with pytest.raises(ValueError):
        itype_list(["1); DROP TABLE x; --"])


def test_queries_filter_in_sql_by_date_and_type():
    q = daily_query((1, 2, 4), "2004-01-01", "2025-08-29")
    assert "caldt BETWEEN '2004-01-01' AND '2025-08-29'" in q
    assert "itype IN (1, 2, 4)" in q
    assert "COUNT(*)" not in q
    assert "COUNT(*) AS n" in daily_query((1, 2, 4), "2004-01-01", "2025-08-29", True)
    assert "itype IN (1, 2, 4)" in issue_query((1, 2, 4), "2004-01-01")
    assert "tmatdt >= '2004-01-01'" in summary_query("2004-01-01")


def test_choose_itypes_adds_the_type_that_looks_like_bills():
    assert choose_itypes(NORMAL) == (1, 2, 4)


def test_the_bill_limit_is_400_days_inclusive():
    assert choose_itypes(summary([(1, 1, 9999), (2, 1, 3650), (5, 1, 400)])) == (
        1,
        2,
        5,
    )
    with pytest.raises(SystemExit):
        choose_itypes(summary([(1, 1, 9999), (2, 1, 3650), (5, 1, 401)]))


def test_choose_itypes_aborts_when_there_are_no_bills():
    with pytest.raises(SystemExit) as stopped:
        choose_itypes(summary([(1, 90, 10950), (2, 500, 3650)]))
    assert "no bills" in str(stopped.value.code)


def test_assert_not_too_big():
    assert_not_too_big(5_000_000)
    with pytest.raises(SystemExit):
        assert_not_too_big(10_000_001)


class FakeWrds:
    """A stand-in for ``wrds.Connection`` that answers by the shape of the query."""

    connections = []

    def __init__(self, wrds_username=None):
        self.queries, self.closed = [], False
        FakeWrds.connections.append(self)

    def raw_sql(self, query, date_cols=None):
        self.queries.append(query)
        if "GROUP BY itype" in query:
            return self.summary
        if "COUNT(*) AS n" in query:
            return pd.DataFrame({"n": [self.n_rows]})
        if "crspm.tfz_dly" in query:
            return pd.DataFrame(
                {"kytreasno": [1], "caldt": [pd.Timestamp("2020-01-02")]}
            )
        return pd.DataFrame({"kytreasno": [1], "itype": [4]})

    def close(self):
        self.closed = True


def install(monkeypatch, summary_frame, n_rows=1000):
    FakeWrds.connections = []
    FakeWrds.summary, FakeWrds.n_rows = summary_frame, n_rows
    monkeypatch.setitem(sys.modules, "wrds", types.SimpleNamespace(Connection=FakeWrds))


def test_pull_uses_one_connection_and_closes_it(monkeypatch, capsys):
    install(monkeypatch, NORMAL)
    daily, issues = pull_crsp_treasury("2004-01-01", "2025-08-29", "me")
    assert len(FakeWrds.connections) == 1  # one connection: one Duo push
    db = FakeWrds.connections[0]
    assert db.closed
    assert len(db.queries) == 4  # the summary, the count, the quotes, the issues
    assert "itype IN (1, 2, 4)" in db.queries[2]
    assert len(daily) == 1 and len(issues) == 1
    assert "(1, 2, 4)" in capsys.readouterr().out


def test_pull_downloads_nothing_when_there_are_no_bills(monkeypatch):
    install(monkeypatch, summary([(1, 90, 10950), (2, 500, 3650)]))
    with pytest.raises(SystemExit):
        pull_crsp_treasury("2004-01-01", "2025-08-29", "me")
    db = FakeWrds.connections[0]
    assert db.closed
    assert len(db.queries) == 1  # only the summary was asked for


def test_pull_downloads_nothing_when_the_count_is_too_big(monkeypatch):
    install(monkeypatch, NORMAL, n_rows=10_000_001)
    with pytest.raises(SystemExit):
        pull_crsp_treasury("2004-01-01", "2025-08-29", "me")
    db = FakeWrds.connections[0]
    assert db.closed
    assert len(db.queries) == 2  # the summary and the count, no data
