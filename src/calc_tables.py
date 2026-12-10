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
}
LABELS = {
    "box_spx": "Option implied SPX",
    "box_djx": "Option implied DJX",
    "libor": "LIBOR implied",
    "gsw": "Government bond",
    "ois": "OIS",
    "gc_repo": "GC repo",
}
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
    for row, tenor_m, stats in paper_rows(number):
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
    rows = paper_rows(number)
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


## Running --------------------------------------------------------------------

BUILDERS = {
    "table_1": build_table_1,
    "table_2": build_table_2,
    "table_3": build_table_3,
    "table_4": build_table_4,
    "filter_funnel": build_filter_funnel,
    "box_r2_coverage": build_box_r2_coverage,
    "box_quote_rule": build_box_quote_rule,
    "box_vs_zerocd": build_box_vs_zerocd,
    "gsw_vs_cmt": build_gsw_vs_cmt,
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
