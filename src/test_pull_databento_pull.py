"""Tests for pull_zq_event_trades with a fake Databento client. No network."""

import sys
import types

import pandas as pd
import pytest

import pull_databento
from pull_databento import pull_zq_event_trades


def write_calendar(tmp_path, rows):
    """A calendar file in the format of ``data_manual/fomc_announcements.csv``."""
    path = tmp_path / "fomc_announcements.csv"
    lines = ["date,time_et,scheduled"] + [f"{d},{t},True" for d, t in rows]
    path.write_text("\n".join(lines) + "\n")
    return path


def make_trades(rows):
    """Trades in the shape of ``get_range(...).to_df().reset_index()``."""
    df = pd.DataFrame(rows, columns=["ts_event", "symbol", "price", "size"])
    df["ts_event"] = pd.to_datetime(df["ts_event"], utc=True)
    return df


class FakeStore:
    def __init__(self, df):
        self.df = df

    def to_df(self):
        return self.df.set_index("ts_event")


class FakeDatabento:
    """A stand-in for ``databento.Historical`` that records every call."""

    def __init__(self, trades_by_start, cost=0.0, n_records=100):
        self.trades_by_start = trades_by_start
        self.cost, self.n_records = cost, n_records
        self.calls = []
        self.metadata = self
        self.timeseries = self

    def get_dataset_range(self, dataset):
        return {"start": "2010-06-06T00:00:00Z", "end": "2026-12-09T09:00:00Z"}

    def get_cost(self, **query):
        self.calls.append(("cost", query["start"]))
        return self.cost

    def get_record_count(self, **query):
        self.calls.append(("count", query["start"]))
        return self.n_records

    def get_range(self, **query):
        self.calls.append(("range", query["start"]))
        return FakeStore(self.trades_by_start.get(query["start"], make_trades([])))


def install_fake(monkeypatch, tmp_path, fake):
    historical = types.SimpleNamespace(Historical=lambda key: fake)
    monkeypatch.setitem(sys.modules, "databento", historical)
    monkeypatch.setattr(pull_databento, "MANUAL_DATA_DIR", tmp_path)


def test_pull_zq_event_trades_prices_every_window_before_pulling(
    monkeypatch, tmp_path, capsys
):
    write_calendar(
        tmp_path,
        [("2009-12-16", "14:15"), ("2018-01-31", "14:00"), ("2018-03-21", "14:00")],
    )
    trades = make_trades([("2018-01-31T19:00:05Z", "ZQG8", 98.5, 3)])
    fake = FakeDatabento({"2018-01-31T17:00:00": trades})
    install_fake(monkeypatch, tmp_path, fake)
    out = pull_zq_event_trades("2004-01-01", "2025-08-29")
    assert list(out["event_id"]) == ["2018-01-31"]
    # the 2009 event is before the data, so it is never even priced
    assert [c for c in fake.calls if c[1].startswith("2009")] == []
    # each window is priced, then counted, then pulled, in that order
    assert fake.calls[:3] == [
        ("cost", "2018-01-31T17:00:00"),
        ("count", "2018-01-31T17:00:00"),
        ("range", "2018-01-31T17:00:00"),
    ]
    assert "['2018-03-21']" in capsys.readouterr().out  # a window with no trade


def test_pull_zq_event_trades_never_downloads_when_the_cost_is_not_zero(
    monkeypatch, tmp_path
):
    write_calendar(tmp_path, [("2018-01-31", "14:00")])
    fake = FakeDatabento({}, cost=0.25)
    install_fake(monkeypatch, tmp_path, fake)
    with pytest.raises(SystemExit):
        pull_zq_event_trades("2004-01-01", "2025-08-29")
    assert [c for c in fake.calls if c[0] == "range"] == []
