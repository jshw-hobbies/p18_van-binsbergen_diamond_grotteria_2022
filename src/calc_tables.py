"""Write the report's tables, from the calc stage's outputs.

All domains: each owner adds the functions for their own tables. Stage: tables.

Each table has a name (``table_4``, ``filter_funnel``, ...) and a builder in
``BUILDERS``. ``dodo.py`` runs one ``calc_tables:<name>`` subtask per table, each
depending on that table's inputs only, so a table builds as soon as its inputs
exist. Build one by hand with ``python src/calc_tables.py table_4``.

Outputs, in ``OUTPUT_DIR/tables/``
---------------------------------
- ``<name>.tex``: a ``tabular`` for the report to ``\\input``, so the report
  has no hand-typed numbers. The caption lives in the report.
- ``table_{N}.parquet`` for each table in ``paper_values.py``: one row per
  number, with columns ``row, tenor_m, stat, value``, over the paper's sample
  (``START_DATE`` to ``REPLICATION_END``). ``test_replication.py`` reads it.

Domain A's tables
-----------------
- ``table_1`` and ``table_3``: SPX and DJX box rates against the benchmarks
  (``benchmark_rates``: ``libor`` is source ``libor_om``, ``gsw`` is ``gsw``,
  ``ois`` is ``ois_bbg``). A series that's missing, such as OIS without the
  Bloomberg export, gives no row, and its replication test fails: that is a
  finding to report, not a test to skip.
  Table 1 also has two rows of our own (``EXTRA_ROWS``): the futures-implied
  OIS stand-in (``ois_zq``, source ``zq_implied``, from June 2010) and the box
  rate minus it. They aren't tested, since the paper's sample starts in 2004.
- ``table_4``: DJX minus SPX.
- ``filter_funnel``: the option quotes left after each filter, F0 to F5.
- ``box_r2_coverage``: by year, the fit of the box-rate regressions and how
  often each fixed tenor can be interpolated (a data-validation exhibit, #21).
- ``box_quote_rule``: robustness. The box rates with and without the paper's
  1.5x quote rule (``calc_box_rates.quote_rule``), declared in ``clean_options``
  before any box rate was computed.
- ``box_vs_zerocd``: validation (#7). SPX box rates against the OptionMetrics
  zero curve, before 2008 and from 2008 on.
- ``gsw_vs_cmt``: validation (#21). GSW zero-coupon yields against FRED's
  constant-maturity Treasury yields, both from ``benchmark_rates``, by sample and
  tenor. Domain B.

Domain C's table
----------------
- ``table_11``: the paper's five Treasury arbitrage spreads (Table 11), mean and
  standard deviation in bp, ours beside the paper's. Only the 6-month spread is
  built. STRIP, on-the-run and notes-vs-bonds rows give no row in
  ``table_11.parquet``, so their replication tests fail: a finding to report.

Domain D's table
----------------
- ``table_7``: an OLS regression of the daily 12-month DJX - SPX gap on a
  constant and the logs of the four daily median relative bid-ask spreads
  (``bidask_daily``: DJX and SPX, calls and puts), with Newey-West t-statistics.
  Our spreads come from end-of-day quotes after clean_options' filters, while
  the paper's come from its intraday data, so the spread levels (and hence the
  constant) differ; the replication tests check only that R² and the bid-ask
  coefficients are small, as in the paper.

Statistics (Tables 1, 3 and 4)
------------------------------
The rows and statistics are those of ``paper_values.py``. A row is a series,
such as ``box_spx``, or a difference ``a_minus_b``, which is computed date by
date on the dates where both exist. A benchmark level, such as ``gsw``, uses
only the dates where the table's box rate exists, so a panel's level and spread
rows share one sample. Each statistic uses the dates the row has in the sample:
``mean``; ``std``, the sample standard deviation; and ``ar1``,
the slope of a regression of each day's value on the previous observation's.
Rates are decimals, continuously compounded. The ``.tex`` shows our numbers,
the paper's, and ours over the update sample (2019 to ``END_DATE``).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

import paper_values as pv
from settings import END_DATE, REPLICATION_END, START_DATE, config

DATA_DIR = config("DATA_DIR")
OUTPUT_DIR = config("OUTPUT_DIR")
TABLES_DIR = Path(OUTPUT_DIR) / "tables"

UPDATE_START = "2019-01-01"  # the update sample: the years after the paper's
SAMPLES = {
    "replication": (START_DATE, REPLICATION_END),
    "update": (UPDATE_START, END_DATE),
}

## A row name in paper_values.py -> where its series comes from.
BOX_SERIES = {"box_spx": "SPX", "box_djx": "DJX"}
BENCHMARK_SERIES = {
    "libor": "libor_om",
    "gsw": "gsw",
    "ois": "ois_bbg",
    "gc_repo": "gc_repo",
    "ois_zq": "zq_implied",
}
LABELS = {
    "box_spx": "Option implied SPX",
    "box_djx": "Option implied DJX",
    "libor": "LIBOR implied",
    "gsw": "Government bond",
    "ois": "OIS",
    "gc_repo": "GC repo",
    "ois_zq": "OIS, fed funds futures (2010--)",
}
## Rows we add to a paper table: not in paper_values.py, so the Paper column
## reads n/a and test_replication.py doesn't test them. Table 1's OIS rows are
## empty without Bloomberg, so the futures-implied stand-in (``zq_implied``,
## from June 2010) gets rows of its own: its sample can't match the paper's.
EXTRA_ROWS = {1: ("ois_zq", "box_spx_minus_ois_zq")}
STAT_LABELS = {"mean": "Mean", "std": "St. dev.", "ar1": "AR(1), daily"}
TABLE_COLUMNS = ["row", "tenor_m", "stat", "value"]


## Statistics ----------------------------------------------------------------


def ar1(series):
    """The slope of a regression of each value on the previous observation's."""
    x = series.to_numpy("float64")
    if len(x) < 3:
        return np.nan
    lag, now = x[:-1] - x[:-1].mean(), x[1:] - x[1:].mean()
    return float(lag @ now / (lag @ lag)) if lag @ lag > 0 else np.nan


STATS = {
    "mean": lambda s: float(s.mean()),
    "std": lambda s: float(s.std(ddof=1)),
    "ar1": ar1,
}


def clip(s, sample):
    """The part of a date-indexed series inside the sample, both ends included.

    ``sample`` is a name in ``SAMPLES`` or a ``(start, end)`` pair of ISO dates.
    """
    start, end = SAMPLES[sample] if isinstance(sample, str) else sample
    if s.empty:
        return s
    return s[(s.index >= pd.Timestamp(start)) & (s.index <= pd.Timestamp(end))]


## Tables 1, 3 and 4: rows from paper_values.py ------------------------------


def series(name, tenor_m, box, benchmarks):
    """The daily series of one row of ``paper_values.py``, indexed by date.

    ``name`` is a series in ``BOX_SERIES`` or ``BENCHMARK_SERIES``, or a
    difference ``a_minus_b``, taken on the dates where both exist. A series
    with no data gives an empty Series.
    """
    if "_minus_" in name:
        a, b = name.split("_minus_")
        both = pd.concat(
            [series(a, tenor_m, box, benchmarks), series(b, tenor_m, box, benchmarks)],
            axis=1,
            join="inner",
        )
        return (both.iloc[:, 0] - both.iloc[:, 1]).rename(name)
    if name in BOX_SERIES:
        df = box[(box["index"] == BOX_SERIES[name]) & (box["tenor_m"] == tenor_m)]
    elif name in BENCHMARK_SERIES:
        if benchmarks is None:
            return pd.Series(dtype="float64", name=name)
        source = BENCHMARK_SERIES[name]
        df = benchmarks[
            (benchmarks["source"] == source) & (benchmarks["tenor_m"] == tenor_m)
        ]
    else:
        raise KeyError(f"no series for row {name!r}")
    return df.set_index("date")["rate"].sort_index().dropna().rename(name)


def paper_rows(number):
    """The ``(row, tenor_m, stats)`` lines of Table ``number`` in paper_values."""
    table = pv.TABLES[number]
    if "stats" in table:  # one line per series: (row, tenor_m) -> by stat
        return [(row, tenor_m, table["stats"]) for row, tenor_m in table["rows"]]
    stats = tuple(table["rows"])  # one line per statistic: stat -> by tenor
    return [(table["row"], tenor_m, stats) for tenor_m in table["tenors_m"]]


def table_rows(number):
    """``paper_rows`` plus ``EXTRA_ROWS`` at each of the table's tenors."""
    rows = paper_rows(number)
    stats = rows[0][2]
    tenors = dict.fromkeys(t for _, t, _ in rows)
    extra = [(row, t, stats) for t in tenors for row in EXTRA_ROWS.get(number, ())]
    return rows + extra


def box_row(number, tenor_m):
    """The box-rate row of Table ``number`` at ``tenor_m``, or None if it has none."""
    for row, t, _ in paper_rows(number):
        if t == tenor_m and row in BOX_SERIES:
            return row
    return None


def summarize(number, box, benchmarks, sample="replication"):
    """Table ``number``'s numbers over ``sample``, as ``TABLE_COLUMNS``.

    A benchmark row (``libor``, ``gsw``, ``ois``) uses only the dates where the
    table's box rate at that tenor exists, so a panel's level rows and spread
    rows share one sample. A row whose series is empty in the sample gives no
    lines.
    """
    lines = []
    for row, tenor_m, stats in table_rows(number):
        s = clip(series(row, tenor_m, box, benchmarks), sample)
        anchor = box_row(number, tenor_m)
        if row in BENCHMARK_SERIES and anchor is not None:
            s = s[s.index.isin(series(anchor, tenor_m, box, benchmarks).index)]
        if s.empty:
            continue
        lines += [(row, tenor_m, stat, STATS[stat](s)) for stat in stats]
    return pd.DataFrame(lines, columns=TABLE_COLUMNS)


def paper_numbers(number):
    """The paper's numbers for Table ``number``, as ``TABLE_COLUMNS``, in decimals."""
    return pd.DataFrame(
        [
            (r["row"], r["tenor_m"], r["stat"], pv.to_decimal(r["value"], r["units"]))
            if r["stat"] != "ar1"
            else (r["row"], r["tenor_m"], r["stat"], r["value"])
            for r in pv.records()
            if r["table"] == number and r["value"] is not None
        ],
        columns=TABLE_COLUMNS,
    )


def label(row):
    """The row's label in the ``.tex``: ``LABELS``, or "a minus b" for a difference."""
    if "_minus_" in row:
        a, b = row.split("_minus_")
        return f"{label(a)} $-$ {label(b)}"
    return LABELS[row]


def fmt(value, digits):
    """A number for LaTeX, in math mode so that a minus prints; n/a if missing."""
    if value is None or not np.isfinite(value):
        return "n/a"
    return f"${value:.{digits}f}$"


def comparison_tex(number, box, benchmarks, digits):
    """The ``.tex`` of Table 1, 3 or 4: ours, the paper's, and ours in the update.

    One panel per tenor. For each statistic, three columns: ours over the
    paper's sample, the paper's, and ours over the update sample.
    """
    numbers = {
        "ours": summarize(number, box, benchmarks, "replication"),
        "paper": paper_numbers(number),
        "update": summarize(number, box, benchmarks, "update"),
    }
    lookup = {
        k: v.set_index(["row", "tenor_m", "stat"])["value"] for k, v in numbers.items()
    }
    rows = table_rows(number)
    stats = rows[0][2]
    update_years = f"{UPDATE_START[:4]}--{END_DATE[:4]}"
    replication_years = f"{START_DATE[:4]}--{REPLICATION_END[:4]}"

    lines = [
        r"\begin{tabular}{l" + "rrr" * len(stats) + "}",
        r"\toprule",
        " & "
        + " & ".join(
            rf"\multicolumn{{3}}{{c}}{{{STAT_LABELS[stat]}}}" for stat in stats
        )
        + r" \\",
        " & "
        + " & ".join(
            f"Ours {replication_years} & Paper & Ours {update_years}" for _ in stats
        )
        + r" \\",
    ]
    n_cols = 1 + 3 * len(stats)
    for tenor_m in dict.fromkeys(t for _, t, _ in rows):
        panel = rf"\textit{{{tenor_m}-month maturity}}"
        lines += [r"\midrule", rf"\multicolumn{{{n_cols}}}{{l}}{{{panel}}} \\"]
        for row, t, _ in rows:
            if t != tenor_m:
                continue
            cells = []
            for stat in stats:
                d = 4 if stat == "ar1" else digits
                for k in ("ours", "paper", "update"):
                    cells.append(fmt(lookup[k].get((row, t, stat)), d))
            lines.append(f"{label(row)} & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def write_paper_table(number, box, benchmarks, digits, tables_dir=TABLES_DIR):
    """Write ``table_{number}.parquet`` (for the tests) and ``table_{number}.tex``."""
    tables_dir = Path(tables_dir)
    tables_dir.mkdir(parents=True, exist_ok=True)
    ours = summarize(number, box, benchmarks, "replication")
    ours.to_parquet(tables_dir / f"table_{number}.parquet", index=False)
    tex = comparison_tex(number, box, benchmarks, digits)
    (tables_dir / f"table_{number}.tex").write_text(tex, encoding="utf-8")
    missing = {(r, t) for r, t, _ in paper_rows(number)} - set(
        zip(ours["row"], ours["tenor_m"])
    )
    for row, tenor_m in sorted(missing):
        print(f"[calc_tables] table_{number}: no data for {row} at {tenor_m}m")
    print(f"[calc_tables] wrote table_{number}: {len(ours)} numbers")


def read_box(data_dir=DATA_DIR):
    return pd.read_parquet(Path(data_dir) / "box_rates_fixed_tenor.parquet")


def read_benchmarks(data_dir=DATA_DIR):
    return pd.read_parquet(Path(data_dir) / "benchmark_rates.parquet")


def build_table_1(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """Table 1: SPX box rates against LIBOR, government bonds and OIS."""
    write_paper_table(1, read_box(data_dir), read_benchmarks(data_dir), 4, tables_dir)


def build_table_2(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """Table 2: 3-month SPX box rates against government bonds, OIS and GC repo.

    OIS and GC repo come only from Bloomberg, which the pipeline doesn't pull, so
    without a manual export their rows are absent and print n/a.
    """
    if 2 not in pv.TABLES:
        raise RuntimeError(
            "Table 2's paper values aren't typed in yet: fill in TABLE_2 in "
            "paper_values.py by hand from the PDF, then add it to TABLES"
        )
    write_paper_table(2, read_box(data_dir), read_benchmarks(data_dir), 4, tables_dir)


def build_table_3(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """Table 3: DJX box rates against government bonds."""
    write_paper_table(3, read_box(data_dir), read_benchmarks(data_dir), 4, tables_dir)


def build_table_4(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """Table 4: DJX minus SPX box rates. Needs no benchmark."""
    write_paper_table(4, read_box(data_dir), None, 5, tables_dir)


## Table 7: the DJX - SPX gap on bid-ask spreads (domain D) ------------------

## Regressor name in paper_values.py -> (index, cp) in bidask_daily.
T7_REGRESSORS = {
    "ln_ba_djx_call": ("DJX", "C"),
    "ln_ba_djx_put": ("DJX", "P"),
    "ln_ba_spx_call": ("SPX", "C"),
    "ln_ba_spx_put": ("SPX", "P"),
}
T7_TERMS = ["const", *T7_REGRESSORS]  # the order of Table 7's rows
T7_LABELS = {
    "const": "Constant",
    "ln_ba_djx_call": "ln(bid-ask DJX call)",
    "ln_ba_djx_put": "ln(bid-ask DJX put)",
    "ln_ba_spx_call": "ln(bid-ask SPX call)",
    "ln_ba_spx_put": "ln(bid-ask SPX put)",
}


def table7_frame(box, bidask, tenor_m=12):
    """One row per date: the DJX - SPX gap (``gap``) and the four log spreads.

    The gap is Table 4's ``box_djx_minus_box_spx`` at ``tenor_m``. Each spread is
    ``bidask_daily``'s daily median (ask - bid) / mid for one index and option
    type, logged. A date enters only if it has the gap and all four spreads,
    and all four are positive (the log needs it; clean_options already drops
    zero bids, so a nonpositive median would be a data error).
    """
    gap = series("box_djx_minus_box_spx", tenor_m, box, None).rename("gap")
    wide = bidask.pivot_table(
        index="date", columns=["index", "cp"], values="med_rel_spread"
    )
    spreads = pd.DataFrame(
        {name: wide.get(key) for name, key in T7_REGRESSORS.items()},
        index=wide.index,
    )
    spreads = spreads[(spreads > 0).all(axis=1)]
    df = pd.concat([gap, np.log(spreads)], axis=1, join="inner").dropna()
    df.index.name = "date"
    return df.sort_index()


def newey_west_lags(n_obs):
    """Newey and West's (1994) rule of thumb, floor(4 (T/100)^(2/9))."""
    return int(np.floor(4 * (n_obs / 100) ** (2 / 9)))


def table7_regression(df):
    """OLS of ``gap`` on a constant and the four log spreads.

    Returns ``{"coef": {term: ...}, "tstat": {term: ...}, "r2": ..., "n_obs": ...,
    "lags": ...}``. The t-statistics use Newey-West standard errors, because the
    daily gap is autocorrelated (Table 4's AR(1) is about 0.3), and plain OLS
    standard errors would overstate the t-statistics. The paper doesn't say which
    standard errors it used, so its t-statistics are reported, not tested.
    """
    import statsmodels.api as sm

    X = sm.add_constant(df[list(T7_REGRESSORS)], has_constant="add")
    lags = newey_west_lags(len(df))
    fit = sm.OLS(df["gap"], X).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return {
        "coef": dict(fit.params),
        "tstat": dict(fit.tvalues),
        "r2": float(fit.rsquared),
        "n_obs": int(fit.nobs),
        "lags": lags,
    }


def table7_numbers(result, tenor_m=12):
    """A regression result as ``TABLE_COLUMNS``, with the stat names of paper_values."""
    row = pv.TABLES[7]["row"]
    lines = []
    for term in T7_TERMS:
        lines.append((row, tenor_m, f"coef_{term}", result["coef"][term]))
        lines.append((row, tenor_m, f"tstat_{term}", result["tstat"][term]))
    lines.append((row, tenor_m, "r2", result["r2"]))
    return pd.DataFrame(lines, columns=TABLE_COLUMNS)


def table7_tex(results):
    """The ``.tex`` of Table 7: ours, the paper's, and ours in the update.

    ``results`` maps "ours", "paper" and "update" to a number lookup indexed by
    stat (``coef_const``, ``tstat_const``, ..., ``r2``), or None if that sample
    has no data. t-statistics go in parentheses under each coefficient.
    """
    cols = ("ours", "paper", "update")

    def cell(key, stat, digits, parens=False):
        lookup = results[key]
        value = None if lookup is None else lookup.get(stat)
        text = fmt(value, digits)
        return f"({text})" if parens and text != "n/a" else text

    update_years = f"{UPDATE_START[:4]}--{END_DATE[:4]}"
    replication_years = f"{START_DATE[:4]}--{REPLICATION_END[:4]}"
    lines = [
        r"\begin{tabular}{lrrr}",
        r"\toprule",
        f" & Ours {replication_years} & Paper & Ours {update_years}" + r" \\",
        r"\midrule",
    ]
    for term in T7_TERMS:
        lines.append(
            f"{T7_LABELS[term]} & "
            + " & ".join(cell(k, f"coef_{term}", 5) for k in cols)
            + r" \\"
        )
        lines.append(
            " & "
            + " & ".join(cell(k, f"tstat_{term}", 2, parens=True) for k in cols)
            + r" \\"
        )
    lines += [
        r"\midrule",
        "$R^2$ & " + " & ".join(cell(k, "r2", 3) for k in cols) + r" \\",
        r"\bottomrule",
        r"\end{tabular}",
    ]
    return "\n".join(lines) + "\n"


def write_table_7(box, bidask, tables_dir=TABLES_DIR, tenor_m=12):
    """Write ``table_7.parquet`` (replication sample, for the tests) and ``.tex``."""
    tables_dir = Path(tables_dir)
    tables_dir.mkdir(parents=True, exist_ok=True)
    df = table7_frame(box, bidask, tenor_m)
    min_obs = len(T7_TERMS) + 1  # a regression needs more dates than terms
    results, ours = {}, None
    for sample in SAMPLES:
        part = df.loc[clip(df["gap"], sample).index]
        if len(part) < min_obs:
            print(f"[calc_tables] table_7: only {len(part)} dates in {sample}")
            results[sample] = None
            continue
        result = table7_regression(part)
        numbers = table7_numbers(result, tenor_m)
        results[sample] = numbers.set_index("stat")["value"]
        print(
            f"[calc_tables] table_7 {sample}: {result['n_obs']} dates, "
            f"Newey-West lags {result['lags']}, R2 {result['r2']:.3f}"
        )
        if sample == "replication":
            ours = numbers
    if ours is None:
        ours = pd.DataFrame(columns=TABLE_COLUMNS)
    ours.to_parquet(tables_dir / "table_7.parquet", index=False)
    paper = paper_numbers(7).set_index("stat")["value"]
    tex = table7_tex(
        {"ours": results["replication"], "paper": paper, "update": results["update"]}
    )
    (tables_dir / "table_7.tex").write_text(tex, encoding="utf-8")
    print(f"[calc_tables] wrote table_7: {len(ours)} numbers")


def read_bidask(data_dir=DATA_DIR):
    return pd.read_parquet(Path(data_dir) / "bidask_daily.parquet")


def build_table_7(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """Table 7: the 12-month DJX - SPX gap regressed on log bid-ask spreads."""
    write_table_7(read_box(data_dir), read_bidask(data_dir), tables_dir)


## The extension: executable box rates (domain D) ---------------------------

EXT_LEGS = ("mid", "lend", "borrow")
EXT_TENOR_M = 12
EXT_CHART = Path(OUTPUT_DIR) / "extension_band_12m.html"
## Borrow first, then lend filled up to it: the shaded band is the trading cost.
EXT_COLORS = {"borrow": "#b2182b", "lend": "#2166ac", "mid": "#333333"}


def executable_fixed_tenor(by_expiry, tenor_m=EXT_TENOR_M):
    """12-month mid, lending and borrowing rates, one row per date x index x threshold.

    Each leg is interpolated across expiries exactly as ``calc_box_rates``
    interpolates ``rate_ts`` (linear, no extrapolation, same maximum gap), on
    the expiries where that leg is finite. A date enters only if all three legs
    have a 12-month rate, so the spreads compare like with like.
    """
    from calc_box_rates import interpolate_tenors

    out = []
    for width, part in by_expiry.groupby("min_rel_width"):
        legs = []
        for leg in EXT_LEGS:
            curve = part.rename(columns={f"rate_{leg}": "rate_ts"})
            fixed = interpolate_tenors(curve, tenors_m=(tenor_m,))
            legs.append(fixed.set_index(["date", "index"])["rate"].rename(leg))
        both = pd.concat(legs, axis=1, join="inner").dropna().reset_index()
        both["min_rel_width"] = width
        out.append(both)
    cols = ["date", "index", "min_rel_width", *EXT_LEGS]
    if not out:
        return pd.DataFrame(columns=cols)
    return pd.concat(out, ignore_index=True)[cols]


def extension_summary(fixed):
    """Mean spreads in bp by index, threshold and sample.

    ``mid_minus_lend``: what a lender gives up by trading at the asks.
    ``borrow_minus_mid``: what a borrower pays above the mid by trading at the bids.
    ``borrow_minus_lend``: the whole band. Also the number of days.
    """
    rows = []
    for (index, width), g in fixed.groupby(["index", "min_rel_width"]):
        g = g.set_index("date")
        for sample in SAMPLES:
            part = g.loc[clip(g["mid"], sample).index]
            if part.empty:
                continue
            rows.append(
                {
                    "index": index,
                    "min_rel_width": width,
                    "sample": sample,
                    "mid_minus_lend": 1e4 * (part["mid"] - part["lend"]).mean(),
                    "borrow_minus_mid": 1e4 * (part["borrow"] - part["mid"]).mean(),
                    "borrow_minus_lend": 1e4 * (part["borrow"] - part["lend"]).mean(),
                    "n_days": len(part),
                }
            )
    return pd.DataFrame(rows)


def extension_tex(summary):
    """The ``.tex``: one row per index and threshold, the three spreads per sample."""
    names = {
        "replication": f"{START_DATE[:4]}--{REPLICATION_END[:4]}",
        "update": f"{UPDATE_START[:4]}--{END_DATE[:4]}",
    }
    stats = ("mid_minus_lend", "borrow_minus_mid", "borrow_minus_lend", "n_days")
    heads = ("Mid $-$ lend", "Borrow $-$ mid", "Borrow $-$ lend", "Days")
    lookup = summary.set_index(["index", "min_rel_width", "sample"])
    lines = [
        r"\begin{tabular}{ll" + "rrrr" * len(SAMPLES) + "}",
        r"\toprule",
        " & & "
        + " & ".join(rf"\multicolumn{{4}}{{c}}{{{names[s]}}}" for s in SAMPLES)
        + r" \\",
        r"Index & Min.\ width & " + " & ".join(heads * len(SAMPLES)) + r" \\",
        r"\midrule",
    ]
    for index, width in dict.fromkeys(zip(summary["index"], summary["min_rel_width"])):
        cells = []
        for sample in SAMPLES:
            key = (index, width, sample)
            for stat in stats:
                if key not in lookup.index:
                    cells.append("n/a")
                elif stat == "n_days":
                    cells.append(f"{int(lookup.loc[key, stat]):,}")
                else:
                    cells.append(fmt(lookup.loc[key, stat], 1))
        label_ = f"{index} & {width:.0%}".replace("%", r"\%")
        lines.append(f"{label_} & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def with_treasury(fixed, benchmarks, tenor_m=EXT_TENOR_M):
    """``fixed`` with a ``gsw`` column: the 12-month GSW Treasury yield that day.

    Only dates with a GSW yield are kept, so every comparison uses one sample.
    """
    gsw = series("gsw", tenor_m, None, benchmarks).rename("gsw")
    return fixed.merge(gsw, left_on="date", right_index=True, how="inner")


def treasury_summary(fixed):
    """The extension's question, by index, threshold and sample.

    ``mid_minus_gsw`` is the paper's convenience yield on these days and pairs;
    ``lend_minus_gsw`` is what a lender who buys the box at the asks earns over
    the Treasury. If ``lend_minus_gsw`` stays positive, the convenience yield
    survives trading costs. ``lend_above_pct`` is the share of days it does.
    """
    rows = []
    for (index, width), g in fixed.groupby(["index", "min_rel_width"]):
        g = g.set_index("date")
        for sample in SAMPLES:
            part = g.loc[clip(g["mid"], sample).index]
            if part.empty:
                continue
            rows.append(
                {
                    "index": index,
                    "min_rel_width": width,
                    "sample": sample,
                    "mid_minus_gsw": 1e4 * (part["mid"] - part["gsw"]).mean(),
                    "lend_minus_gsw": 1e4 * (part["lend"] - part["gsw"]).mean(),
                    "lend_above_pct": 100 * (part["lend"] > part["gsw"]).mean(),
                    "n_days": len(part),
                }
            )
    return pd.DataFrame(rows)


def treasury_tex(summary):
    """The ``.tex`` of the Treasury comparison, laid out like ``extension.tex``."""
    names = {
        "replication": f"{START_DATE[:4]}--{REPLICATION_END[:4]}",
        "update": f"{UPDATE_START[:4]}--{END_DATE[:4]}",
    }
    stats = ("mid_minus_gsw", "lend_minus_gsw", "lend_above_pct", "n_days")
    heads = (
        r"Mid $-$ GSW (bp)",
        r"Lend $-$ GSW (bp)",
        r"Lend $>$ GSW (\% days)",
        "Days",
    )
    lookup = summary.set_index(["index", "min_rel_width", "sample"])
    lines = [
        r"\begin{tabular}{ll" + "rrrr" * len(SAMPLES) + "}",
        r"\toprule",
        " & & "
        + " & ".join(rf"\multicolumn{{4}}{{c}}{{{names[s]}}}" for s in SAMPLES)
        + r" \\",
        r"Index & Min.\ width & " + " & ".join(heads * len(SAMPLES)) + r" \\",
        r"\midrule",
    ]
    for index, width in dict.fromkeys(zip(summary["index"], summary["min_rel_width"])):
        cells = []
        for sample in SAMPLES:
            key = (index, width, sample)
            for stat in stats:
                if key not in lookup.index:
                    cells.append("n/a")
                elif stat == "n_days":
                    cells.append(f"{int(lookup.loc[key, stat]):,}")
                else:
                    cells.append(fmt(lookup.loc[key, stat], 1))
        label_ = f"{index} & {width:.0%}".replace("%", r"\%")
        lines.append(f"{label_} & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def extension_chart(fixed, path=EXT_CHART, width=None):
    """An interactive chart of the 12-month lending, mid and borrowing rates.

    One panel per index, at the main width threshold. The shaded band between
    the lending and borrowing rates is what trading at executable quotes costs.
    With a ``gsw`` column, the 12-month Treasury yield is drawn dotted: the
    convenience yield survives trading costs where it stays below the band.
    """
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    from calc_box_executable import MIN_REL_WIDTH_MAIN

    width = MIN_REL_WIDTH_MAIN if width is None else width
    main = fixed[np.isclose(fixed["min_rel_width"], width)]
    indexes = sorted(main["index"].unique())
    fig = make_subplots(
        rows=max(len(indexes), 1), cols=1, shared_xaxes=True, subplot_titles=indexes
    )
    for i, index in enumerate(indexes, start=1):
        g = main[main["index"] == index].sort_values("date")
        for leg, color in EXT_COLORS.items():
            fig.add_trace(
                go.Scatter(
                    x=g["date"],
                    y=100 * g[leg],
                    name=leg,
                    legendgroup=leg,
                    showlegend=i == 1,
                    line={"color": color, "width": 1},
                    fill="tonexty" if leg == "lend" else None,
                    fillcolor="rgba(150,150,150,0.25)",
                ),
                row=i,
                col=1,
            )
        if "gsw" in g:
            fig.add_trace(
                go.Scatter(
                    x=g["date"],
                    y=100 * g["gsw"],
                    name="Treasury (GSW)",
                    legendgroup="gsw",
                    showlegend=i == 1,
                    line={"color": "#1b7837", "width": 1, "dash": "dot"},
                ),
                row=i,
                col=1,
            )
        fig.update_yaxes(title_text="Rate (%)", row=i, col=1)
    fig.update_layout(
        title=(
            "12-month box rates at executable quotes "
            f"(pairs at least {width:.0%} wide)"
        ),
        hovermode="x unified",
        height=350 * max(len(indexes), 1),
    )
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(path, include_plotlyjs="cdn")


def write_extension(
    by_expiry, benchmarks=None, tables_dir=TABLES_DIR, chart_path=EXT_CHART
):
    """Write ``extension.tex``, ``extension_vs_treasury.tex`` and the chart.

    Without ``benchmarks``, the Treasury table and the chart's Treasury line are
    left out.
    """
    tables_dir = Path(tables_dir)
    tables_dir.mkdir(parents=True, exist_ok=True)
    fixed = executable_fixed_tenor(by_expiry)
    summary = extension_summary(fixed)
    (tables_dir / "extension.tex").write_text(extension_tex(summary), encoding="utf-8")
    if benchmarks is not None:
        fixed = with_treasury(fixed, benchmarks)
        tex = treasury_tex(treasury_summary(fixed))
        (tables_dir / "extension_vs_treasury.tex").write_text(tex, encoding="utf-8")
    extension_chart(fixed, chart_path)
    print(f"[calc_tables] wrote extension: {len(fixed):,} date x index x width rows")


def build_extension(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """The extension's tables and chart, from ``box_executable_by_expiry`` and GSW."""
    by_expiry = pd.read_parquet(Path(data_dir) / "box_executable_by_expiry.parquet")
    write_extension(by_expiry, read_benchmarks(data_dir), tables_dir)


## The filter funnel ----------------------------------------------------------


def funnel_tex(funnel):
    """The filter funnel as a ``tabular``: quotes in, out and kept, by index.

    ``funnel`` is ``option_filter_funnel``: one row per index and filter, in
    order, with counts in option quotes (a matched pair counts as two).
    """
    indexes = list(dict.fromkeys(funnel["index"]))
    filters = list(dict.fromkeys(funnel["filter"]))
    by = funnel.set_index(["index", "filter"])
    lines = [
        r"\begin{tabular}{l" + "rrr" * len(indexes) + "}",
        r"\toprule",
        " & " + " & ".join(rf"\multicolumn{{3}}{{c}}{{{i}}}" for i in indexes) + r" \\",
        "Filter & " + " & ".join("In & Out & Kept" for _ in indexes) + r" \\",
        r"\midrule",
    ]
    for name in filters:
        cells = []
        for index in indexes:
            rows_in, rows_out = by.loc[(index, name), ["rows_in", "rows_out"]]
            kept = 100 * rows_out / rows_in if rows_in else np.nan
            cells += [f"{rows_in:,}", f"{rows_out:,}", rf"{kept:.1f}\%"]
        lines.append(f"{name} & " + " & ".join(cells).replace(",", "{,}") + r" \\")
    lines.append(r"\midrule")
    cells = []
    for index in indexes:
        first = by.loc[(index, filters[0]), "rows_in"]
        last = by.loc[(index, filters[-1]), "rows_out"]
        cells += [f"{first:,}", f"{last:,}", rf"{100 * last / first:.1f}\%"]
    lines.append("All filters & " + " & ".join(cells).replace(",", "{,}") + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def build_filter_funnel(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """The filter-funnel table, from ``option_filter_funnel.parquet``."""
    funnel = pd.read_parquet(Path(data_dir) / "option_filter_funnel.parquet")
    Path(tables_dir).mkdir(parents=True, exist_ok=True)
    (Path(tables_dir) / "filter_funnel.tex").write_text(
        funnel_tex(funnel), encoding="utf-8"
    )
    print(f"[calc_tables] wrote filter_funnel: {len(funnel)} rows")


## The R² and coverage exhibit ------------------------------------------------


def r2_coverage(by_expiry, fixed_tenor):
    """By index and year: the fit of the box-rate regressions and the coverage.

    Columns: ``index, year, n_days`` (dates with any expiry), ``one_minus_r2``
    (the median of 1 - R² across expiries, times 10^6), ``n_strikes`` (the
    median strikes per expiry), ``se_bp`` (the median standard error of
    ``rate_ols``, in basis points), and ``cov_{m}m`` for each tenor: the
    percentage of days with an interpolated rate.
    """
    be = by_expiry.assign(year=by_expiry["date"].dt.year)
    out = be.groupby(["index", "year"]).agg(
        n_days=("date", "nunique"),
        one_minus_r2=("r2_ols", lambda r: 1e6 * (1 - r).median()),
        n_strikes=("n_strikes", "median"),
        se_bp=("se_ols", lambda s: 1e4 * s.median()),
    )
    ft = fixed_tenor.assign(year=fixed_tenor["date"].dt.year)
    days = ft.groupby(["index", "year", "tenor_m"])["date"].nunique().unstack()
    for tenor_m in days.columns:
        out[f"cov_{tenor_m}m"] = 100 * days[tenor_m].reindex(out.index) / out["n_days"]
    return out.fillna({c: 0.0 for c in out.columns if c.startswith("cov_")})


def r2_coverage_tex(table, tenors=(18, 30)):
    """The exhibit as a ``tabular``: one line per year, SPX then DJX side by side."""
    present = set(table.index.get_level_values("index"))
    indexes = [i for i in ("SPX", "DJX") if i in present] + sorted(
        present - {"SPX", "DJX"}
    )
    cols = [
        ("one_minus_r2", r"$1-R^2$ ($\times 10^{6}$)", 2),
        ("n_strikes", "Strikes", 0),
        ("se_bp", "s.e. (bp)", 2),
        *[(f"cov_{m}m", f"{m}m days (\\%)", 0) for m in tenors],
    ]
    years = sorted(set(table.index.get_level_values("year")))
    lines = [
        r"\begin{tabular}{l" + "r" * len(cols) * len(indexes) + "}",
        r"\toprule",
        " & "
        + " & ".join(rf"\multicolumn{{{len(cols)}}}{{c}}{{{i}}}" for i in indexes)
        + r" \\",
        "Year & " + " & ".join(h for _ in indexes for _, h, _ in cols) + r" \\",
        r"\midrule",
    ]
    for year in years:
        cells = []
        for index in indexes:
            row = table.loc[(index, year)] if (index, year) in table.index else None
            for col, _, digits in cols:
                value = None if row is None else row.get(col)
                cells.append(fmt(value, digits))
        lines.append(f"{year} & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def build_box_r2_coverage(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """The R² and coverage exhibit, from the two box-rate outputs."""
    by_expiry = pd.read_parquet(Path(data_dir) / "box_rates_by_expiry.parquet")
    table = r2_coverage(by_expiry, read_box(data_dir))
    Path(tables_dir).mkdir(parents=True, exist_ok=True)
    (Path(tables_dir) / "box_r2_coverage.tex").write_text(
        r2_coverage_tex(table), encoding="utf-8"
    )
    print(f"[calc_tables] wrote box_r2_coverage: {len(table)} index-years")


## Robustness: the 1.5x quote rule --------------------------------------------

ROBUST_TENORS = (6, 12, 18)  # the tenors of Tables 1, 3 and 4


def difference_stats(a, b):
    """Statistics of ``b - a`` on the dates both series have, rates in decimals.

    Returns the two means over those dates, the mean and standard deviation of
    the difference in basis points, the mean absolute difference in basis
    points, and the number of shared dates.
    """
    both = pd.concat([a.rename("a"), b.rename("b")], axis=1, join="inner").dropna()
    diff = both["b"] - both["a"]
    return {
        "mean_a": both["a"].mean(),
        "mean_b": both["b"].mean(),
        "diff_bp": 1e4 * diff.mean(),
        "diff_sd_bp": 1e4 * diff.std(ddof=1),
        "abs_diff_bp": 1e4 * diff.abs().mean(),
        "n_both": len(both),
    }


def quote_rule_comparison(main, robust, tenors=ROBUST_TENORS):
    """The main box rates against the 1.5x quote-rule ones, by sample, index, tenor.

    ``main`` and ``robust`` are ``box_rates_fixed_tenor`` frames, without and
    with ``calc_box_rates.quote_rule``. ``days_pct`` is the share of the main
    specification's days that still have a rate under the rule.
    """
    rows = []
    for sample in SAMPLES:
        for row, index in BOX_SERIES.items():
            for tenor_m in tenors:
                a = clip(series(row, tenor_m, main, None), sample)
                b = clip(series(row, tenor_m, robust, None), sample)
                stats = difference_stats(a, b)
                days = 100 * stats["n_both"] / len(a) if len(a) else np.nan
                rows.append(
                    {
                        "sample": sample,
                        "index": index,
                        "tenor_m": tenor_m,
                        **stats,
                        "days_pct": days,
                    }
                )
    return pd.DataFrame(rows)


def sample_label(sample):
    """``2004--2018`` for a name in ``SAMPLES``, or for a ``(start, end)`` pair."""
    start, end = SAMPLES[sample] if isinstance(sample, str) else sample
    return f"{start[:4]}--{end[:4]}"


def quote_rule_tex(table):
    """The quote-rule comparison as a ``tabular``: one panel per sample."""
    lines = [
        r"\begin{tabular}{llrrrrr}",
        r"\toprule",
        r" & & \multicolumn{2}{c}{Mean rate (\%)}"
        r" & \multicolumn{2}{c}{Rule $-$ main (bp)} & Days \\",
        r"Index & Tenor & Main & 1.5$\times$ rule & Mean & St. dev."
        r" & kept (\%) \\",
    ]
    for sample, panel in table.groupby("sample", sort=False):
        lines += [
            r"\midrule",
            rf"\multicolumn{{7}}{{l}}{{\textit{{{sample_label(sample)}}}}} \\",
        ]
        for r in panel.itertuples():
            cells = [
                fmt(100 * r.mean_a, 2),
                fmt(100 * r.mean_b, 2),
                fmt(r.diff_bp, 2),
                fmt(r.diff_sd_bp, 2),
                fmt(r.days_pct, 1),
            ]
            lines.append(f"{r.index} & {r.tenor_m}m & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def build_box_quote_rule(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """Robustness: box rates with and without the paper's 1.5x quote rule."""
    robust = pd.read_parquet(
        Path(data_dir) / "box_rates_fixed_tenor_quote_rule.parquet"
    )
    table = quote_rule_comparison(read_box(data_dir), robust)
    Path(tables_dir).mkdir(parents=True, exist_ok=True)
    (Path(tables_dir) / "box_quote_rule.tex").write_text(
        quote_rule_tex(table), encoding="utf-8"
    )
    print(f"[calc_tables] wrote box_quote_rule: {len(table)} lines")


## Validation: SPX box rates against the OptionMetrics zero curve --------------

## Before 2008, bank credit risk was small, so the box rate should sit close to
## OptionMetrics' LIBOR-based zero curve (issue #7). From 2008 on, the two can
## part. Fixed before the comparison was first run.
ZEROCD_PERIODS = (("2004-01-01", "2007-12-31"), ("2008-01-01", REPLICATION_END))


def box_vs_zerocd(box, benchmarks, periods=ZEROCD_PERIODS, tenors=ROBUST_TENORS):
    """SPX box rates against ``libor_om`` (the zero curve), by period and tenor."""
    rows = []
    for period in periods:
        for tenor_m in tenors:
            a = clip(series("libor", tenor_m, box, benchmarks), period)
            b = clip(series("box_spx", tenor_m, box, benchmarks), period)
            rows.append(
                {"period": period, "tenor_m": tenor_m, **difference_stats(a, b)}
            )
    return pd.DataFrame(rows)


def box_vs_zerocd_tex(table):
    """The zero-curve check as a ``tabular``: one line per period and tenor."""
    lines = [
        r"\begin{tabular}{llrrrrrr}",
        r"\toprule",
        r" & & \multicolumn{2}{c}{Mean rate (\%)}"
        r" & \multicolumn{3}{c}{Box $-$ zero curve (bp)} & \\",
        r"Period & Tenor & SPX box & Zero curve & Mean & St. dev. & Mean abs."
        r" & Days \\",
        r"\midrule",
    ]
    for r in table.itertuples():
        cells = [
            fmt(100 * r.mean_b, 2),
            fmt(100 * r.mean_a, 2),
            fmt(r.diff_bp, 2),
            fmt(r.diff_sd_bp, 2),
            fmt(r.abs_diff_bp, 2),
            f"{r.n_both:,}".replace(",", "{,}"),
        ]
        lines.append(
            f"{sample_label(r.period)} & {r.tenor_m}m & " + " & ".join(cells) + r" \\"
        )
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def build_box_vs_zerocd(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """Validation: SPX box rates against the OptionMetrics zero curve."""
    table = box_vs_zerocd(read_box(data_dir), read_benchmarks(data_dir))
    Path(tables_dir).mkdir(parents=True, exist_ok=True)
    (Path(tables_dir) / "box_vs_zerocd.tex").write_text(
        box_vs_zerocd_tex(table), encoding="utf-8"
    )
    print(f"[calc_tables] wrote box_vs_zerocd: {len(table)} lines")


## Validation: GSW against constant-maturity Treasury yields (domain B) -------

## Two Treasury curves from different sources: GSW zero-coupon yields, fitted to
## off-the-run notes and bonds, and FRED's constant-maturity (CMT) par yields, read
## off on-the-run securities (bills at the short end). They should be close but
## not equal: the gap measures how far our Treasury benchmark depends on the
## choice of curve.
CMT_TENORS = (3, 6, 12, 18, 30)  # every fixed tenor of the box rates


def benchmark_series(benchmarks, source, tenor_m):
    """One source of ``benchmark_rates`` at one tenor, indexed by date."""
    df = benchmarks[
        (benchmarks["source"] == source) & (benchmarks["tenor_m"] == tenor_m)
    ]
    return df.set_index("date")["rate"].sort_index().dropna()


def gsw_vs_cmt(benchmarks, samples=("replication", "update"), tenors=CMT_TENORS):
    """GSW minus CMT, by sample and tenor: ``difference_stats`` plus the largest gap."""
    rows = []
    for sample in samples:
        for tenor_m in tenors:
            cmt = clip(benchmark_series(benchmarks, "cmt", tenor_m), sample)
            gsw = clip(benchmark_series(benchmarks, "gsw", tenor_m), sample)
            stats = difference_stats(cmt, gsw)  # b - a: GSW minus CMT
            both = pd.concat([cmt, gsw], axis=1, join="inner").dropna()
            gap = (both.iloc[:, 1] - both.iloc[:, 0]).abs()
            stats["max_abs_bp"] = 1e4 * gap.max() if len(gap) else np.nan
            rows.append({"sample": sample, "tenor_m": tenor_m, **stats})
    return pd.DataFrame(rows)


def gsw_vs_cmt_tex(table):
    """The GSW against CMT check as a ``tabular``: one line per sample and tenor."""
    lines = [
        r"\begin{tabular}{llrrrrrrr}",
        r"\toprule",
        r" & & \multicolumn{2}{c}{Mean yield (\%)}"
        r" & \multicolumn{4}{c}{GSW $-$ CMT (bp)} & \\",
        r"Sample & Tenor & GSW & CMT & Mean & St. dev. & Mean abs. & Max abs."
        r" & Days \\",
        r"\midrule",
    ]
    for r in table.itertuples():
        cells = [
            fmt(100 * r.mean_b, 2),
            fmt(100 * r.mean_a, 2),
            fmt(r.diff_bp, 1),
            fmt(r.diff_sd_bp, 1),
            fmt(r.abs_diff_bp, 1),
            fmt(r.max_abs_bp, 1),
            f"{r.n_both:,}".replace(",", "{,}"),
        ]
        lines.append(
            f"{sample_label(r.sample)} & {r.tenor_m}m & " + " & ".join(cells) + r" \\"
        )
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def build_gsw_vs_cmt(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """Validation: GSW zero-coupon yields against constant-maturity Treasury yields."""
    table = gsw_vs_cmt(read_benchmarks(data_dir))
    Path(tables_dir).mkdir(parents=True, exist_ok=True)
    (Path(tables_dir) / "gsw_vs_cmt.tex").write_text(
        gsw_vs_cmt_tex(table), encoding="utf-8"
    )
    print(f"[calc_tables] wrote gsw_vs_cmt: {len(table)} lines")


## Table 11 (domain C) ---------------------------------------------------------

## Our series for each row of Table 11 in paper_values.py, by its name in
## ``treasury_spreads``. A row missing here is not built (STRIP, on-the-run, notes
## vs bonds): it gets no row in table_11.parquet, so its replication test fails.
TABLE_11_OURS = {"six_month_spread": "six_month"}

TABLE_11_LABELS = {
    "six_month_spread": "6 month spread",
    "strip_spread": "STRIP spread",
    "on_the_run_all_bonds": "On the run, all bonds",
    "on_the_run_10y_bond": "On the run, 10 year bond",
    "notes_vs_bonds": "Notes vs bonds",
}


def table_11_stats(spreads, sample):
    """Mean and standard deviation, in bp, of each Table 11 spread we build.

    ``spreads`` is ``treasury_spreads`` (``date, spread, value_bp``) and ``sample``
    a ``(start, end)`` pair of ISO dates, both ends included. Returns
    ``{row: {"mean": ..., "std": ...}}`` for the rows in ``TABLE_11_OURS``; a row
    with no data in the sample gives NaN.
    """
    out = {}
    for row, name in TABLE_11_OURS.items():
        s = spreads.loc[spreads["spread"] == name].set_index("date")["value_bp"]
        s = clip(s.sort_index(), sample)
        out[row] = {"mean": s.mean(), "std": s.std()}
    return out


def table_11_rows(stats):
    """The replication-sample numbers as ``row, tenor_m, stat, value`` (decimals).

    ``tenor_m`` comes from ``paper_values``, so our rows line up with the paper's.
    ``stats`` is in bp; the values here are decimal rates, as the tests read them.
    A paper row we do not build has no row here.
    """
    import paper_values as pv

    rows = [
        {"row": row, "tenor_m": tenor_m, "stat": stat, "value": value * pv.UNITS["bp"]}
        for (row, tenor_m) in pv.TABLES[11]["rows"]
        for stat, value in stats.get(row, {}).items()
    ]
    return pd.DataFrame(rows, columns=["row", "tenor_m", "stat", "value"])


def table_11_tex(ours, paper, update):
    """Table 11 as a ``tabular``: the paper's five spreads, mean and std in bp.

    ``ours`` and ``update`` come from ``table_11_stats`` over the paper's sample
    and the update sample; ``paper`` maps each row to its printed ``(mean, std)``
    in bp. Each statistic has three columns: ours, the paper's, ours in the update.
    A row we do not build shows n/a for ours and for the update.
    """
    lines = [
        r"\begin{tabular}{lrrrrrr}",
        r"\toprule",
        r" & \multicolumn{3}{c}{Mean (bp)} & \multicolumn{3}{c}{St.\ dev.\ (bp)} \\",
        r"Spread & Ours & Paper & Update & Ours & Paper & Update \\",
        r"\midrule",
    ]
    for row, (paper_mean, paper_std) in paper.items():
        cells = []
        for stat, paper_value in (("mean", paper_mean), ("std", paper_std)):
            cells += [
                fmt(ours.get(row, {}).get(stat), 2),
                fmt(paper_value, 2),
                fmt(update.get(row, {}).get(stat), 2),
            ]
        lines.append(f"{TABLE_11_LABELS[row]} & " + " & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def build_table_11(data_dir=DATA_DIR, tables_dir=TABLES_DIR):
    """Table 11: government bond arbitrages, ours beside the paper's.

    Only the 6-month spread is built: STRIPS are not in CRSP, and the on-the-run
    and notes-vs-bonds spreads are not built yet. ``table_11.parquet`` holds our
    numbers over the paper's sample, for ``test_replication.py``; ``table_11.tex``
    shows all five rows, with the paper's values beside our n/a.
    """
    import paper_values as pv

    spreads = pd.read_parquet(Path(data_dir) / "treasury_spreads.parquet")
    ours = table_11_stats(spreads, (START_DATE, REPLICATION_END))
    update = table_11_stats(spreads, (UPDATE_START, END_DATE))
    table = pv.TABLES[11]
    to_bp = pv.UNITS[table["units"]] / pv.UNITS["bp"]
    paper = {
        row: tuple(v * to_bp for v in values)
        for (row, _), values in table["rows"].items()
    }
    tables_dir = Path(tables_dir)
    tables_dir.mkdir(parents=True, exist_ok=True)
    table_11_rows(ours).to_parquet(tables_dir / "table_11.parquet", index=False)
    with open(tables_dir / "table_11.tex", "w", encoding="utf-8", newline="\n") as f:
        f.write(table_11_tex(ours, paper, update))


## Running --------------------------------------------------------------------

BUILDERS = {
    "table_1": build_table_1,
    "table_2": build_table_2,
    "table_3": build_table_3,
    "table_4": build_table_4,
    "table_7": build_table_7,
    "extension": build_extension,
    "filter_funnel": build_filter_funnel,
    "box_r2_coverage": build_box_r2_coverage,
    "box_quote_rule": build_box_quote_rule,
    "box_vs_zerocd": build_box_vs_zerocd,
    "gsw_vs_cmt": build_gsw_vs_cmt,
    "table_11": build_table_11,
}


def main(names):
    unknown = [n for n in names if n not in BUILDERS]
    if not names or unknown:
        raise SystemExit(
            "usage: python src/calc_tables.py NAME ...; "
            f"NAME is one of {list(BUILDERS)}"
        )
    for name in names:
        BUILDERS[name]()


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.startswith("--")])
