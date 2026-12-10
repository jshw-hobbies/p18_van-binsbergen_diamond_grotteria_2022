"""Tests for pull_databento on synthetic data. No network, no API key."""

import pandas as pd
import pytest

from pull_databento import (
    PARENTS,
    assert_query_is_free,
    build_query,
    clamp_dates,
    contract_month,
    parent_of,
    tidy_daily_bars,
)


class FakeMetadata:
    """Stands in for ``client.metadata``: only the dataset's date range."""

    def __init__(self, start, end):
        self.available = {"start": start, "end": end}

    def get_dataset_range(self, dataset):
        return self.available


class FakeClient:
    def __init__(self, start="2010-06-06T00:00:00.000000000Z", end=None):
        end = end or "2026-12-09T09:53:22.089103000Z"
        self.metadata = FakeMetadata(start, end)


def make_bars(rows):
    """Daily bars in the shape of ``get_range(...).to_df().reset_index()``."""
    df = pd.DataFrame(rows, columns=["ts_event", "symbol"])
    df["ts_event"] = pd.to_datetime(df["ts_event"], utc=True)
    for col in ("open", "high", "low", "close"):
        df[col] = 95.0
    df["volume"] = 10
    return df


def test_guard_passes_when_free(capsys):
    assert_query_is_free(0.0)
    assert "$0.00" in capsys.readouterr().out


@pytest.mark.parametrize("cost", [0.0001, 0.5, 120.0])
def test_guard_aborts_on_any_positive_cost(cost, capsys):
    with pytest.raises(SystemExit):
        assert_query_is_free(cost)
    assert "ABORTING" in capsys.readouterr().out


def test_build_query_is_one_dict_for_cost_and_pull():
    query = build_query("ohlcv-1d", "2010-06-07", "2025-08-30")
    assert query == {
        "dataset": "GLBX.MDP3",
        "symbols": ["ZQ.FUT", "SR1.FUT", "SR3.FUT", "GE.FUT"],
        "stype_in": "parent",
        "schema": "ohlcv-1d",
        "start": "2010-06-07",
        "end": "2025-08-30",
    }
    assert query["symbols"] == list(PARENTS.values())


def test_clamp_dates_starts_at_the_dataset_start_and_ends_the_day_after():
    start, end = clamp_dates(FakeClient(), "2004-01-01", "2025-08-29")
    assert start == "2010-06-06"  # CME data begins here, not in 2004
    assert end == "2025-08-30"  # Databento's end is exclusive


def test_clamp_dates_keeps_a_start_inside_the_dataset():
    start, _ = clamp_dates(FakeClient(), "2012-03-01", "2012-03-31")
    assert start == "2012-03-01"


def test_clamp_dates_stops_at_the_end_of_the_data():
    client = FakeClient(end="2025-08-20T00:00:00.000000000Z")
    _, end = clamp_dates(client, "2004-01-01", "2025-08-29")
    assert end == "2025-08-20"


def test_clamp_dates_raises_when_nothing_is_left():
    with pytest.raises(ValueError, match="No data"):
        clamp_dates(FakeClient(), "2004-01-01", "2005-01-01")


@pytest.mark.parametrize(
    "symbol, parent",
    [
        ("ZQU6", "ZQ"),
        ("ZQF0", "ZQ"),
        ("SR1K5", "SR1"),
        ("SR3Z4", "SR3"),
        ("GEH3", "GE"),
        ("ZQU6-ZQZ6", None),  # calendar spread
        ("SR3H5-SR3M5", None),
        ("GEH3-GEM3", None),
        ("ZQUU", None),
        ("ZNU6", None),  # another family
    ],
)
def test_parent_of_outright_contracts_only(symbol, parent):
    assert parent_of(symbol) == parent


@pytest.mark.parametrize(
    "symbol, bar_date, month",
    [
        ("ZQU6", "2016-05-02", "2016-09-01"),  # a few months out
        ("ZQU6", "2016-09-30", "2016-09-01"),  # still trading in its own month
        ("ZQF1", "2010-06-07", "2011-01-01"),  # the same symbol...
        ("ZQF1", "2019-03-01", "2021-01-01"),  # ...ten years later
        ("SR3H5", "2024-12-02", "2025-03-01"),  # across a year end
        ("GEZ0", "2010-06-07", "2010-12-01"),
        ("GEZ0", "2018-01-02", "2020-12-01"),  # Eurodollars list far out
    ],
)
def test_contract_month_resolves_the_year_digit_from_the_bar_date(
    symbol, bar_date, month
):
    assert contract_month(symbol, bar_date) == pd.Timestamp(month)


def test_contract_month_rejects_a_spread():
    with pytest.raises(ValueError, match="outright"):
        contract_month("ZQU6-ZQZ6", "2016-05-02")


def test_tidy_keeps_outrights_labels_parents_and_sorts(capsys):
    bars = make_bars(
        [
            ("2012-06-04T00:00:00Z", "SR3Z4"),
            ("2012-06-04T00:00:00Z", "ZQU2"),
            ("2012-06-04T00:00:00Z", "ZQU2-ZQZ2"),
            ("2012-06-01T00:00:00Z", "ZQU2"),
            ("2012-06-04T00:00:00Z", "GEH3"),
        ]
    )
    out = tidy_daily_bars(bars)
    assert list(out.columns) == [
        "date", "parent", "symbol", "contract_month",
        "open", "high", "low", "close", "volume",
    ]  # fmt: skip
    assert list(out["symbol"]) == ["GEH3", "SR3Z4", "ZQU2", "ZQU2"]
    assert list(out["parent"]) == ["GE", "SR3", "ZQ", "ZQ"]
    assert list(out["date"]) == [
        pd.Timestamp("2012-06-04"),
        pd.Timestamp("2012-06-04"),
        pd.Timestamp("2012-06-01"),
        pd.Timestamp("2012-06-04"),
    ]
    assert list(out["contract_month"]) == [
        pd.Timestamp("2013-03-01"),
        pd.Timestamp("2014-12-01"),
        pd.Timestamp("2012-09-01"),
        pd.Timestamp("2012-09-01"),
    ]
    assert out["date"].dt.tz is None
    assert "dropped 1 rows" in capsys.readouterr().out


def test_tidy_date_is_the_utc_trading_date():
    """An ohlcv-1d bar is stamped 00:00 UTC of its trading date."""
    out = tidy_daily_bars(make_bars([("2013-03-20T00:00:00Z", "ZQJ3")]))
    assert out.loc[0, "date"] == pd.Timestamp("2013-03-20")


def test_tidy_keeps_a_reused_symbol_as_two_contracts():
    """ZQF1 is January 2011 in 2010 and January 2021 in 2019: two contracts."""
    bars = make_bars(
        [("2010-12-01T00:00:00Z", "ZQF1"), ("2019-12-02T00:00:00Z", "ZQF1")]
    )
    out = tidy_daily_bars(bars)
    assert list(out["contract_month"]) == [
        pd.Timestamp("2011-01-01"),
        pd.Timestamp("2021-01-01"),
    ]


def test_tidy_raises_on_two_bars_for_one_contract_and_day():
    bars = make_bars(
        [("2012-06-04T00:00:00Z", "ZQU2"), ("2012-06-04T00:00:00Z", "ZQU2")]
    )
    with pytest.raises(ValueError, match="Two daily bars"):
        tidy_daily_bars(bars)


@pytest.mark.wrds
def test_dataset_starts_on_2010_06_06():
    """Live, free: the metadata endpoint only. Needs DATABENTO_API_KEY."""
    import databento as db

    from pull_databento import DATABENTO_API_KEY, DATABENTO_DATASET

    client = db.Historical(key=DATABENTO_API_KEY)
    start = client.metadata.get_dataset_range(DATABENTO_DATASET)["start"]
    assert start.startswith("2010-06-06")
