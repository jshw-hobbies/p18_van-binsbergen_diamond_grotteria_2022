"""Replication tests: our tables against the paper's numbers in paper_values.py.

The tolerances below were committed before any results existed (issue #2), so
the git history shows that they were not tuned to the results. Once results
exist, never loosen one to make a test pass: a failing test is a finding to
report (CLAUDE.md rule 5).

Our numbers
-----------
``calc_tables`` writes the numbers of each table, over the paper's sample
(``START_DATE`` to ``REPLICATION_END``), to ``OUTPUT_DIR/tables/table_{N}.parquet``:
one row per number, with columns ``row, tenor_m, stat, value``. The row and
statistic names are those of ``paper_values.py``, and rates are decimals,
continuously compounded. A test skips while its table's file doesn't exist,
or while its paper value hasn't been typed in.

Tolerances (the proposal in issue #2)
-------------------------------------
- Means, Tables 1 and 3: within 10bp of the paper. For a spread, also the same
  sign as the paper (e.g. box above government). The sign check covers every
  spread in these tables, not only box minus government, so for a small spread
  it's stricter than the 10bp: 6m LIBOR minus box is 7bp in the paper, and a
  sign flip there fails the test even within 10bp. That is a finding to report.
- Standard deviations, Tables 1 and 3: within 30% of the paper's.
- Table 4 (DJX minus SPX), mean: within 5bp.
- Table 4, standard deviation: from 0.7 to 3 times the paper's. It may exceed
  the paper's because our end-of-day quotes are noisier than the paper's
  daily median of minute-level estimates.
- AR(1) coefficients: reported, not tested.

Table 7 (domain D) tests the paper's conclusion, not its numbers: bid-ask
spreads explain little of the DJX - SPX spread. Our bid-ask measure comes from
end-of-day quotes, not the paper's minute-level medians, so its level differs,
and so do the coefficients.

- R2: below 0.15 (the paper's is 0.042).
- Each bid-ask coefficient: below 10bp in absolute value, per unit of log
  spread (about 7bp for a doubling of the spread).
- The constant: reported, not tested. It is the fitted spread when every log
  bid-ask spread is 0, i.e. a spread of 100% of the mid, far outside the data.
- t-stats: reported, not tested. They depend on the standard errors, which the
  paper doesn't specify.

Table 11 (domain C) takes the Tables 1 and 3 rules above: means within 10bp,
standard deviations within 30%. Those rules were committed before any results, but
Table 11 was added after we had seen our 6-month spread, so for this table the
tolerance was not set blind. It is also weak: 10bp is wider than the paper's own
mean for the 6-month spread, so the mean test can hardly fail. Our mean is well
below the paper's; the README and the report state that gap instead. Rows we do not
build (STRIP, on-the-run, notes vs bonds) get no row in table_11.parquet, so their
tests fail, as for OIS in Table 1: a finding to report, not a test to skip.
"""

import functools

import pandas as pd
import pytest

import paper_values as pv
from settings import config

TABLES_DIR = config("OUTPUT_DIR") / "tables"

MEAN_TOL = 10e-4  # 10bp, as a decimal rate
T4_MEAN_TOL = 5e-4  # 5bp
STD_REL_TOL = 0.30  # within 30% of the paper's
T4_STD_RANGE = (0.7, 3.0)  # as multiples of the paper's
T7_R2_MAX = 0.15  # Table 7's R2 must stay small
T7_COEF_MAX = 10e-4  # 10bp per unit of log bid-ask spread

## Paper values that are plausible as printed, once converted to decimals. These
## catch typos and wrong units; they don't involve our results.
PLAUSIBLE_LEVEL = (0.0, 0.10)  # a level's mean: 0% to 10%
PLAUSIBLE_SPREAD = 0.02  # a spread's mean: within 200bp of zero
PLAUSIBLE_STD = (0.0, 0.05)  # any standard deviation: 0 to 500bp

RECORDS = pv.records()


def _case_id(r):
    return f"T{r['table']}-{r['row']}-{r['tenor_m']}m-{r['stat']}"


def _is_spread(r):
    return "_minus_" in r["row"]


def _typed(stat):
    return [r for r in RECORDS if r["stat"] == stat]


@functools.cache
def _our_table(number):
    path = TABLES_DIR / f"table_{number}.parquet"
    if not path.exists():
        return None
    return pd.read_parquet(path).set_index(["row", "tenor_m", "stat"])["value"]


def _paper(case):
    if case["value"] is None or case["units"] is None:
        pytest.skip("paper value not typed in yet")
    return pv.to_decimal(case["value"], case["units"])


def _ours(case):
    ours = _our_table(case["table"])
    if ours is None:
        pytest.skip(f"table_{case['table']}.parquet is not built yet")
    key = (case["row"], case["tenor_m"], case["stat"])
    assert key in ours.index, f"table_{case['table']}.parquet has no {key}"
    return float(ours.loc[key])


def test_every_paper_value_is_typed_in():
    """Every number, and every table's units, is filled in (issue #1)."""
    missing = [_case_id(r) for r in RECORDS if r["value"] is None]
    assert not missing, f"{len(missing)} paper values are None, e.g. {missing[:3]}"
    for number, table in pv.TABLES.items():
        assert table["units"] in pv.UNITS, f"Table {number}: set its units"


@pytest.mark.parametrize("case", RECORDS, ids=_case_id)
def test_paper_value_is_plausible(case):
    """A typo or a wrong unit usually puts a value far out of range."""
    if case["stat"] == "ar1":
        if case["value"] is None:
            pytest.skip("paper value not typed in yet")
        assert -1 < case["value"] < 1
        return
    if case["stat"].startswith("tstat_") or case["stat"] == "r2":  # unitless
        if case["value"] is None:
            pytest.skip("paper value not typed in yet")
        if case["stat"] == "r2":
            assert 0 <= case["value"] <= 1
        else:
            assert abs(case["value"]) < 50
        return
    value = _paper(case)
    if case["stat"] == "std":
        lo, hi = PLAUSIBLE_STD
        assert lo < value < hi
    elif _is_spread(case):
        assert abs(value) < PLAUSIBLE_SPREAD
    else:
        lo, hi = PLAUSIBLE_LEVEL
        assert lo < value < hi


@pytest.mark.parametrize("case", _typed("mean"), ids=_case_id)
def test_mean_matches_the_paper(case):
    paper = _paper(case)
    ours = _ours(case)
    tol = T4_MEAN_TOL if case["table"] == 4 else MEAN_TOL
    assert abs(ours - paper) <= tol, f"ours {ours:.4%}, paper {paper:.4%}"
    if case["table"] != 4 and _is_spread(case):
        assert (ours > 0) == (paper > 0), "the spread has the paper's opposite sign"


@pytest.mark.parametrize("case", _typed("std"), ids=_case_id)
def test_std_matches_the_paper(case):
    paper = _paper(case)
    ours = _ours(case)
    if case["table"] == 4:
        lo, hi = T4_STD_RANGE
    else:
        lo, hi = 1 - STD_REL_TOL, 1 + STD_REL_TOL
    assert lo * paper <= ours <= hi * paper, f"ours {ours:.4%}, paper {paper:.4%}"


T7_BIDASK_COEFS = [
    r for r in RECORDS if r["table"] == 7 and r["stat"].startswith("coef_ln_ba_")
]


@pytest.mark.parametrize("case", _typed("r2"), ids=_case_id)
def test_table7_r2_is_small(case):
    """Bid-ask spreads explain little of the DJX - SPX spread (paper: 4.2%)."""
    ours = _ours(case)
    assert 0 <= ours < T7_R2_MAX, f"ours {ours:.3f}, paper {case['value']}"


@pytest.mark.parametrize("case", T7_BIDASK_COEFS, ids=_case_id)
def test_table7_bidask_coefficient_is_small(case):
    """A doubling of one bid-ask spread moves the DJX - SPX spread by a few bp."""
    ours = _ours(case)
    assert abs(ours) < T7_COEF_MAX, f"ours {ours * 1e4:.2f}bp per log unit"


def test_records_flattens_both_layouts():
    """records() reads a by-series table and a by-statistic table alike."""
    tables = {
        1: {
            "pages": "p. 1",
            "units": "decimal",
            "stats": ("mean", "std"),
            "rows": {("box_spx", 6): (0.02, 0.01)},
        },
        4: {
            "pages": "p. 4",
            "units": "bp",
            "row": "box_djx_minus_box_spx",
            "tenors_m": (6, 12),
            "rows": {"mean": (1.0, 2.0)},
        },
    }
    got = {
        (r["table"], r["row"], r["tenor_m"], r["stat"]): r["value"]
        for r in pv.records(tables)
    }
    assert got == {
        (1, "box_spx", 6, "mean"): 0.02,
        (1, "box_spx", 6, "std"): 0.01,
        (4, "box_djx_minus_box_spx", 6, "mean"): 1.0,
        (4, "box_djx_minus_box_spx", 12, "mean"): 2.0,
    }
    assert pv.to_decimal(5.0, "bp") == pytest.approx(0.0005)
    with pytest.raises(ValueError):  # a line with too few values
        pv.records({1: dict(tables[1], rows={("box_spx", 6): (0.02,)})})
