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
``gsw`` (government bond: the GSW zero-coupon yield) and ``ois``. A spread is
named ``a_minus_b``, for a minus b: ``box_spx_minus_gsw``. Statistics:
``mean``, ``std`` and ``ar1`` (the daily AR(1) coefficient). ``tenor_m`` is the
maturity in months.

Tables 1, 3 and 4 are here (domain A; Table 1 is shared with domain B). To add
another table, follow the same layout and add it to ``TABLES``.
"""

TABLE_1 = {
    "title": "Summary Statistics of SPX Option Implied Interest Rates 2004-2018",
    "pages": "PDF p. 13 (printed p. 11)",
    "units": None,  # as printed: "decimal", "percent" or "bp"
    "stats": ("mean", "std"),  # the columns: Mean, St. Dev.
    "rows": {
        # Zero Coupon Yields: 6 month maturity
        ("box_spx", 6): (None, None),  # Option Implied SPX
        ("libor", 6): (None, None),  # LIBOR Implied
        ("gsw", 6): (None, None),  # Government Bond
        ("ois", 6): (None, None),  # OIS
        ("libor_minus_box_spx", 6): (None, None),  # LIBOR Implied - Option Implied SPX
        ("box_spx_minus_gsw", 6): (None, None),  # Option Implied SPX - Government Bond
        ("box_spx_minus_ois", 6): (None, None),  # Option Implied SPX - OIS
        # Zero Coupon Yields: 12 month maturity
        ("box_spx", 12): (None, None),  # Option Implied SPX
        ("libor", 12): (None, None),  # LIBOR Implied
        ("gsw", 12): (None, None),  # Government Bond
        ("ois", 12): (None, None),  # OIS
        ("libor_minus_box_spx", 12): (None, None),  # LIBOR Implied - Option Implied SPX
        ("box_spx_minus_gsw", 12): (None, None),  # Option Implied SPX - Government Bond
        ("box_spx_minus_ois", 12): (None, None),  # Option Implied SPX - OIS
        # Zero Coupon Yields: 18 month maturity. No LIBOR lines. These four lines
        # are as read from the PDF's text layer, which shows no OIS line:
        # check them against the printed table, and add or remove lines to match.
        ("box_spx", 18): (None, None),  # Option Implied SPX
        ("gsw", 18): (None, None),  # Government Bond
        ("box_spx_minus_gsw", 18): (None, None),  # Option Implied SPX - Government Bond
        ("box_spx_minus_ois", 18): (None, None),  # Option Implied SPX - OIS
    },
}

TABLE_3 = {
    "title": "Summary Statistics of DJX Option Implied Interest Rates 2004-2018",
    "pages": "PDF p. 34 (printed p. 32)",
    "units": None,  # as printed: "decimal", "percent" or "bp"
    "stats": ("mean", "std"),  # the columns: Mean, St. Dev.
    "rows": {
        # Zero Coupon Yields: 6 month maturity
        ("box_djx", 6): (None, None),  # Option Implied DJX
        ("gsw", 6): (None, None),  # Government Bond
        ("box_djx_minus_gsw", 6): (None, None),  # Option Implied DJX - Government Bond
        # Zero Coupon Yields: 12 month maturity
        ("box_djx", 12): (None, None),  # Option Implied DJX
        ("gsw", 12): (None, None),  # Government Bond
        ("box_djx_minus_gsw", 12): (None, None),  # Option Implied DJX - Government Bond
        # Zero Coupon Yields: 18 month maturity
        ("box_djx", 18): (None, None),  # Option Implied DJX
        ("gsw", 18): (None, None),  # Government Bond
        ("box_djx_minus_gsw", 18): (None, None),  # Option Implied DJX - Government Bond
    },
}

TABLE_4 = {
    "title": "Difference between DJX and SPX Option Implied Interest Rates 2004-2018",
    "pages": "PDF p. 35 (printed p. 33)",
    "units": None,  # of the Mean and Stdev lines, as printed (AR(1) has none)
    "row": "box_djx_minus_box_spx",
    "tenors_m": (6, 12, 18),  # the columns: 6-month, 12-month, 18-month
    "rows": {
        "mean": (None, None, None),  # Mean
        "std": (None, None, None),  # Stdev
        "ar1": (None, None, None),  # AR(1) (daily)
    },
}

TABLES = {1: TABLE_1, 3: TABLE_3, 4: TABLE_4}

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
