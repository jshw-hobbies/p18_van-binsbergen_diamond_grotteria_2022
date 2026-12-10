"""The paper's numbers that we replicate, typed by hand from the PDF.

Source: van Binsbergen, Diamond and Grotteria, "Risk-free interest rates", NBER
Working Paper 26138 (August 2019). Table numbers follow the WP; the JFE version
numbers its tables differently.

Rules (CLAUDE.md rule 5, issue #1)
----------------------------------
- Type every number by hand from the PDF, never with AI. The reviewer
  spot-checks a sample against the PDF.
- Copy each number exactly as printed, and set each table's ``units`` to what
  it prints: ``"decimal"`` (0.0123 means 1.23%), ``"percent"`` or ``"bp"``.
- Once results exist, never edit this file to make a test pass: a failing
  replication test is a finding to report. Fix only a typo, and give the page
  in the commit message.

Layout
------
Each table mirrors the printed one, so that it can be typed and checked line by
line. ``pages`` gives the page in the WP's PDF, then the printed page number.

- Tables 1 and 3 print one line per series, with two columns, Mean and St. Dev.:
  ``rows`` maps ``(row, tenor_m)`` to ``(mean, std)``.
- Table 4 prints one line per statistic, with one column per maturity:
  ``rows`` maps each statistic to its values at ``tenors_m``.

``records()`` turns every table into the same tidy rows, which
``test_replication.py`` reads.

Names
-----
Levels: ``box_spx`` and ``box_djx`` (box rates), ``libor`` (LIBOR implied),
``gsw`` (government bond: the GSW zero-coupon yield), ``ois`` and ``gc_repo``. A spread is
named ``a_minus_b``, for a minus b: ``box_spx_minus_gsw``. Statistics:
``mean``, ``std`` and ``ar1`` (the daily AR(1) coefficient). ``tenor_m`` is the
maturity in months.

Tables 1, 3 and 4 are here (domain A; Table 1 is shared with domain B),
Table 2 (domain B) and Table 7 (domain D). To add another table, follow the same layout and add it to
``TABLES``.
"""

TABLE_1 = {
    "title": "Summary Statistics of SPX Option Implied Interest Rates 2004-2018",
    "pages": "PDF p. 13 (printed p. 11)",
    "units": "decimal",  # as printed: "decimal", "percent" or "bp"
    "stats": ("mean", "std"),  # the columns: Mean, St. Dev.
    "rows": {
        # Zero Coupon Yields: 6 month maturity
        ("box_spx", 6): (0.0178, 0.0174),  # Option Implied SPX
        ("libor", 6): (0.0185, 0.0173),  # LIBOR Implied
        ("gsw", 6): (0.0142, 0.0167),  # Government Bond
        ("ois", 6): (0.0143, 0.0178),  # OIS
        ("libor_minus_box_spx", 6): (0.0007, 0.0021),  # LIBOR Implied - Option Implied SPX
        ("box_spx_minus_gsw", 6): (0.0035, 0.0022),  # Option Implied SPX - Government Bond
        ("box_spx_minus_ois", 6): (0.0035, 0.0023),  # Option Implied SPX - OIS
        # Zero Coupon Yields: 12 month maturity
        ("box_spx", 12): (0.0185, 0.0171),  # Option Implied SPX
        ("libor", 12): (0.0210, 0.0160),  # LIBOR Implied
        ("gsw", 12): (0.0148, 0.0164),  # Government Bond
        ("ois", 12): (0.0148, 0.0177),  # OIS
        ("libor_minus_box_spx", 12): (0.0024, 0.0026),  # LIBOR Implied - Option Implied SPX
        ("box_spx_minus_gsw", 12): (0.0037, 0.0021),  # Option Implied SPX - Government Bond
        ("box_spx_minus_ois", 12): (0.0036, 0.0020),  # Option Implied SPX - OIS
        # Zero Coupon Yields: 18 month maturity. No LIBOR lines and no OIS level
        # line: the printed table has just these four lines (checked in #33).
        ("box_spx", 18): (0.0194, 0.0167),  # Option Implied SPX
        ("gsw", 18): (0.0157, 0.0159),  # Government Bond
        ("box_spx_minus_gsw", 18): (0.0037, 0.0021),  # Option Implied SPX - Government Bond
        ("box_spx_minus_ois", 18): (0.0037, 0.0017),  # Option Implied SPX - OIS
    },
}

## Table 2 (domain B): 3-month rates, the box rate against government bonds,
## OIS and GC repo. Same layout as Table 1, with no spread lines (the printed
## table has none).
TABLE_2 = {
    "title": "Summary Statistics of Various (Implied) Interest Rates 2004-2018",
    "pages": "PDF p. 33 (printed p. 31)",
    "units": "decimal",  # as printed: "decimal", "percent" or "bp"
    "stats": ("mean", "std"),  # the columns: Mean, St. Dev.
    "rows": {
        # Zero Coupon Yields: 3-month maturity
        ("box_spx", 3): (0.0174, 0.0176),  # Option Implied SPX
        ("gsw", 3): (0.0142, 0.0169),  # Government Bond
        ("ois", 3): (0.0139, 0.0178),  # OIS
        ("gc_repo", 3): (0.0154, 0.0176),  # GC Repo
    },
}

TABLE_3 = {
    "title": "Summary Statistics of DJX Option Implied Interest Rates 2004-2018",
    "pages": "PDF p. 34 (printed p. 32)",
    "units": "decimal",  # as printed: "decimal", "percent" or "bp"
    "stats": ("mean", "std"),  # the columns: Mean, St. Dev.
    "rows": {
        # Zero Coupon Yields: 6 month maturity
        ("box_djx", 6): (0.0184, 0.0171),  # Option Implied DJX
        ("gsw", 6): (0.0144, 0.0166),  # Government Bond
        ("box_djx_minus_gsw", 6): (0.0040, 0.0029),  # Option Implied DJX - Government Bond
        # Zero Coupon Yields: 12 month maturity
        ("box_djx", 12): (0.0190, 0.0168),  # Option Implied DJX
        ("gsw", 12): (0.0150, 0.0163),  # Government Bond
        ("box_djx_minus_gsw", 12): (0.0040, 0.0023),  # Option Implied DJX - Government Bond
        # Zero Coupon Yields: 18 month maturity
        ("box_djx", 18): (0.0197, 0.0164),  # Option Implied DJX
        ("gsw", 18): (0.0159, 0.0158),  # Government Bond
        ("box_djx_minus_gsw", 18): (0.0039, 0.0021),  # Option Implied DJX - Government Bond
    },
}

TABLE_4 = {
    "title": "Difference between DJX and SPX Option Implied Interest Rates 2004-2018",
    "pages": "PDF p. 35 (printed p. 33)",
    "units": "decimal",  # of the Mean and Stdev lines, as printed (AR(1) has none)
    "row": "box_djx_minus_box_spx",
    "tenors_m": (6, 12, 18),  # the columns: 6-month, 12-month, 18-month
    "rows": {
        "mean": (0.00046, 0.00023, 0.00021),  # Mean
        "std": (0.00224, 0.00121, 0.00103),  # Stdev
        "ar1": (0.4302, 0.49587, 0.5710),  # AR(1) (daily)
    },
}

## Table 7: the 12-month DJX - SPX box-rate spread regressed on the logs of the
## four daily median relative bid-ask spreads (Section 7). One column, so the
## by-statistic layout of Table 4 fits: ``stat`` names the regressor and whether
## the number is its coefficient or its t-stat. The printed column header says
## t-1, but the text describes a same-day regression (see calc_tables).
TABLE_7 = {
    "title": "The Influence of Bid Ask Spreads on Estimated Rates",
    "pages": "PDF p. 40 (printed p. 38)",
    "units": "decimal",  # of the coefficients, as printed (t-stats and R2 have none)
    "row": "box_djx_minus_box_spx",
    "tenors_m": (12,),  # the one column: the 12-month spread
    "rows": {
        "coef_const": (0.0019,),  # Constant
        "tstat_const": (6.51,),  # t-stat
        "coef_ln_ba_djx_call": (0.00026,),  # ln(bid-ask-djx-call)
        "tstat_ln_ba_djx_call": (5.81,),  # t-stat
        "coef_ln_ba_djx_put": (0.00022,),  # ln(bid-ask-djx-put)
        "tstat_ln_ba_djx_put": (4.90,),  # t-stat
        "coef_ln_ba_spx_call": (-0.00004,),  # ln(bid-ask-spx-call)
        "tstat_ln_ba_spx_call": (-0.59,),  # t-stat
        "coef_ln_ba_spx_put": (0.00020,),  # ln(bid-ask-spx-put)
        "tstat_ln_ba_spx_put": (3.37,),  # t-stat
        "r2": (0.042,),  # R2
    },
}

TABLE_11 = {
    "title": "Summary Statistics of Government Bond Arbitrages 2004-2018",
    "pages": "PDF p. 52 (printed p. 50)",
    "units": "bp",  # Mean is printed "(in bp)"; St. Dev. is assumed to be in bp too
    "stats": ("mean", "std"),  # the columns: Mean (in bp), St. Dev.
    "rows": {
        # tenor_m is the maturity where a row has one (6 months, the 10-year
        # bond) and 0 where it spans maturities.
        ("six_month_spread", 6): (6.4388, 6.9544),  # 6 month Spread
        ("strip_spread", 0): (3.8696, 8.8144),  # STRIP Spread
        ("on_the_run_all_bonds", 0): (0.4945, 1.9194),  # On the Run Spread: All Bonds
        ("on_the_run_10y_bond", 120): (2.1587, 2.4044),  # On the Run Spread: 10 year Bond
        ("notes_vs_bonds", 0): (0.3576, 0.9573),  # Notes vs Bonds
    },
}

TABLES = {1: TABLE_1, 2: TABLE_2, 3: TABLE_3, 4: TABLE_4, 7: TABLE_7, 11: TABLE_11}

## What one printed unit is worth, as a decimal rate.
UNITS = {"decimal": 1.0, "percent": 0.01, "bp": 0.0001}


def records(tables=TABLES):
    """Every paper value as a tidy dict.

    Keys: ``table, row, tenor_m, stat, value, units, pages``, where ``value`` is
    as printed. Raises if a line has the wrong number of values.
    """
    out = []
    for number, table in tables.items():
        base = {"table": number, "units": table["units"], "pages": table["pages"]}
        if "stats" in table:  # one line per series: (row, tenor_m) -> by stat
            for (row, tenor_m), values in table["rows"].items():
                for stat, value in zip(table["stats"], values, strict=True):
                    out.append(dict(base, row=row, tenor_m=tenor_m, stat=stat, value=value))
        else:  # one line per statistic: stat -> by tenor
            row = table["row"]
            for stat, values in table["rows"].items():
                for tenor_m, value in zip(table["tenors_m"], values, strict=True):
                    out.append(dict(base, row=row, tenor_m=tenor_m, stat=stat, value=value))
    return out


def to_decimal(value, units):
    """A rate printed in ``units``, as a decimal: the project's units."""
    return value * UNITS[units]
