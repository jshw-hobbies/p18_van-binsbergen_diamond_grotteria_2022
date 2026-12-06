"""Clean the raw OptionMetrics quotes into matched call-put pairs.

Domain A (options panel). Stage: clean.

Input
-----
``DATA_DIR/opprcd_{SPX,DJX}_{YYYY}.parquet`` (from ``pull_optionmetrics``),
read one file at a time.

Outputs
-------
- ``DATA_DIR/clean_option_pairs.parquet``. Grain: date x index x exdate x
  strike. Columns: ``date, index, secid, root, settlement, exdate, days, ttm,
  strike, call_bid, call_ask, put_bid, put_ask, call_mid, put_mid``.
- ``DATA_DIR/option_filter_funnel.parquet``. Grain: index x filter. Columns:
  ``index, filter, rows_in, rows_out``: F0, then F1 to F5 in order, summed over
  the years.

Filters
-------
Each filter is a named function with a docstring giving its rationale, and its
own unit test; ``clean_all`` logs ``rows_in -> rows_out`` for each. The counts
are option quotes throughout, so a matched call-put pair counts as two.

- F0: the SQL maturity window, applied in ``pull_optionmetrics``. Its row comes
  from each raw file's metadata.
- F1 universe: standard, AM-settled contracts; the strike in index points.
- F2 valid quotes: a positive bid below the ask.
- F3 maturity: ``MIN_DAYS <= days <= MAX_DAYS``.
- F4 pairs: a call and a put on the same date, expiry and strike.
- F5 depth: at least ``MIN_STRIKES`` strike pairs per date and expiry.

The paper and these filters
---------------------------
The paper describes its SPX and DJX data in one paragraph (WP section 2.3):
every CBOE quote, the mids of the puts and calls "of all strike prices with a
particular maturity", and a daily median of minute-level estimates. So:

- F4 follows from the estimator itself, which needs P - C at each strike.
- F3's 30-day minimum is the paper's (WP footnote 7); the maximum is ours.
- F1, F2 and F5 are ours. F2 and F5 are the least a mid price and a
  cross-sectional regression need. F1 is a sample choice: the paper doesn't
  say how it treated PM-settled SPXW. AM-settled options carry 82-100% of SPX
  volume at 4 to 20 months through 2018, so the tenors of Tables 1, 3 and 4
  barely depend on it (see the README's deviations).
- There is no spread filter. The paper uses every midpoint and then tests
  whether bid-ask spreads bias the rates (WP section 7, Table 7); filtering on
  spreads would pre-empt that test. ``calc_box_rates`` reports the paper's
  Nikkei quote rule (ask at most 1.5 times the bid, WP p. 28-29) as a
  robustness check, chosen before any box rate was computed.

Maturity
--------
AM-settled index options settle on the opening prices of their expiration day.
Until the February 2015 expiry, OptionMetrics dates them on the Saturday after;
from then on, on the Friday itself. A few long-dated options listed before the
change kept the Saturday date (e.g. 2015-12-19), and expiries moved for a
holiday fall on a Thursday. So the settlement date is the preceding Friday
when ``exdate`` is a Saturday, and ``exdate`` otherwise. ``days`` counts
calendar days from the quote date to the settlement date, and
``ttm = days / 365`` (ACT/365).

Reuse: HW3 ``src/smile.py`` (``parity_forward`` lines up the call and the put
of each strike; here a join on date, expiry and strike does the same).
"""

import time
from pathlib import Path

import pandas as pd

import pull_optionmetrics as pom
from settings import config

DATA_DIR = config("DATA_DIR")
CLEAN_OPTION_PAIRS = "clean_option_pairs.parquet"
FILTER_FUNNEL = "option_filter_funnel.parquet"

MIN_DAYS = 30  # the paper drops maturities under 30 days (WP footnote 7)
## The 30-month tenor (913 days) plus the widest gap allowed between the two
## expiries that bracket a tenor (365 days, calc_box_rates): the longest expiry
## any fixed tenor can use.
MAX_DAYS = 1278
MIN_STRIKES = 5  # strike pairs per date and expiry

PAIR_KEY = ["secid", "date", "exdate", "strike"]
COLUMNS = [
    "date",
    "index",
    "secid",
    "root",
    "settlement",
    "exdate",
    "days",
    "ttm",
    "strike",
    "call_bid",
    "call_ask",
    "put_bid",
    "put_ask",
    "call_mid",
    "put_mid",
]


def _where(df, mask):
    """The rows of ``df`` where ``mask`` is True; a missing value counts as False."""
    return df[mask.fillna(False).astype(bool)]


def f1_universe(quotes):
    """F1: keep standard, AM-settled contracts, and put the strike in index points.

    SPX (AM-settled, on the opening prices) and SPXW (PM-settled, on the close)
    share expiration days since about 2015 but settle on different prices, so a
    box that mixes them is not riskless. The main specification uses the
    AM-settled options, whose expiries cover every tenor. ``am_settlement``
    identifies them in every year; before 2010 ``symbol`` holds old OPRA codes,
    so the root can't. DJX options are all AM-settled.

    ``ss_flag != "0"`` marks nonstandard contracts, such as ones adjusted for a
    corporate action, whose payoff isn't the standard one.

    OptionMetrics stores the strike times 1000: ``strike = strike_price / 1000``.
    """
    out = _where(quotes, (quotes["am_settlement"] == 1) & (quotes["ss_flag"] == "0"))
    return out.assign(strike=out["strike_price"].astype("float64") / 1000)


def f2_valid_quotes(quotes):
    """F2: keep quotes with a positive bid below the ask.

    A zero bid means no one is willing to buy, so the mid is not a price; an ask
    at or below the bid is a stale or erroneous quote.
    """
    bid, ask = quotes["best_bid"], quotes["best_offer"]
    return _where(quotes, (bid > 0) & (ask > bid))


def settlement_date(exdate):
    """The settlement date: the preceding Friday for a Saturday ``exdate``."""
    is_saturday = (exdate.dt.dayofweek == 5).astype("int64")
    return exdate - pd.to_timedelta(is_saturday, unit="D")


def f3_maturity(quotes):
    """F3: keep maturities from ``MIN_DAYS`` to ``MAX_DAYS`` days, and add them.

    Adds ``days`` (calendar days to the settlement date) and ``ttm``
    (``days / 365``). Short maturities are dropped because a small pricing
    error becomes a large error in the rate, which divides by the maturity: the
    paper drops maturities under 30 days. No fixed tenor uses an expiry beyond
    ``MAX_DAYS``.
    """
    days = (settlement_date(quotes["exdate"]) - quotes["date"]).dt.days
    out = quotes.assign(days=days, ttm=days / 365)
    return out[out["days"].between(MIN_DAYS, MAX_DAYS)]


def f4_pairs(quotes):
    """F4: match each call with the put of the same date, expiry and strike.

    Put-call parity, and so the box, needs a call and a put on the same strike
    and expiry; F1 has already kept a single settlement style. A strike with
    more than one call quote, or more than one put quote, is ambiguous, so its
    quotes are dropped. Returns one row per pair, with the bids, asks and mids
    of both legs.
    """
    unique = quotes[~quotes.duplicated([*PAIR_KEY, "cp_flag"], keep=False)]
    legs = {}
    for cp, leg in (("C", "call"), ("P", "put")):
        side = unique[unique["cp_flag"] == cp]
        legs[leg] = side.set_index(PAIR_KEY)[["best_bid", "best_offer"]].rename(
            columns={"best_bid": f"{leg}_bid", "best_offer": f"{leg}_ask"}
        )
    maturity = unique.drop_duplicates(PAIR_KEY).set_index(PAIR_KEY)[["days", "ttm"]]
    pairs = legs["call"].join(legs["put"], how="inner").join(maturity)
    pairs = pairs.astype("float64").reset_index()
    for leg in ("call", "put"):
        pairs[f"{leg}_mid"] = (pairs[f"{leg}_bid"] + pairs[f"{leg}_ask"]) / 2
    return pairs.assign(days=pairs["days"].astype("int64"))


def f5_depth(pairs):
    """F5: keep a date and expiry only if it has at least ``MIN_STRIKES`` pairs.

    The box-rate estimators regress P - C on the strike across strikes: with
    only a few strikes, one bad quote moves the estimate, and the regression's
    R² and standard error mean little.
    """
    n = pairs.groupby(["secid", "date", "exdate"])["strike"].transform("size")
    return pairs[n >= MIN_STRIKES]


FILTERS = (
    ("F1 universe", f1_universe),
    ("F2 valid quotes", f2_valid_quotes),
    ("F3 maturity", f3_maturity),
    ("F4 pairs", f4_pairs),
    ("F5 depth", f5_depth),
)


def n_quotes(df):
    """Option quotes in ``df``: one per raw row, two per matched pair."""
    return 2 * len(df) if "call_mid" in df.columns else len(df)


def clean_quotes(raw, index):
    """Apply F1 to F5 to one raw file. Returns the pairs and the funnel rows."""
    funnel = []
    df = raw
    for name, apply_filter in FILTERS:
        rows_in = n_quotes(df)
        df = apply_filter(df)
        funnel.append({"filter": name, "rows_in": rows_in, "rows_out": n_quotes(df)})
    pairs = df.assign(
        index=index,
        root=index,
        settlement="AM",
        secid=df["secid"].astype("int64"),
    )
    return pairs[COLUMNS], funnel


def clean_all(data_dir=DATA_DIR, indexes=pom.INDEXES, years=None):
    """Clean every raw file. Returns the pairs and the funnel, summed over years."""
    years = pom.years() if years is None else years
    all_pairs, funnel = [], []
    for index in indexes:
        for year in years:
            started = time.perf_counter()
            path = pom.raw_path(index, year, data_dir)
            metadata = pom.read_pull_metadata(path)
            if metadata is None:
                raise FileNotFoundError(
                    f"{path} is missing: run `doit pull_optionmetrics`"
                )
            raw = pd.read_parquet(path)
            f0 = {
                "filter": "F0 SQL maturity window",
                "rows_in": metadata["rows_universe"],
            }
            pairs, rows = clean_quotes(raw, index)
            funnel += [{"index": index, **f0, "rows_out": len(raw)}]
            funnel += [{"index": index, **row} for row in rows]
            all_pairs.append(pairs)
            print(
                f"[clean_options] {index} {year}: {len(raw):,} quotes -> "
                f"{len(pairs):,} pairs ({time.perf_counter() - started:.0f}s)",
                flush=True,
            )
    funnel = (
        pd.DataFrame(funnel)
        .groupby(["index", "filter"], sort=False, as_index=False)[
            ["rows_in", "rows_out"]
        ]
        .sum()
    )
    for index, name, rows_in, rows_out in funnel.itertuples(index=False, name=None):
        print(f"[clean_options] {index} {name}: {rows_in:,} -> {rows_out:,}")
    pairs = pd.concat(all_pairs, ignore_index=True)
    pairs = pairs.sort_values(["index", "date", "exdate", "strike"], ignore_index=True)
    return pairs, funnel


def main(data_dir=DATA_DIR):
    pairs, funnel = clean_all(data_dir)
    pairs.to_parquet(Path(data_dir) / CLEAN_OPTION_PAIRS, index=False)
    funnel.to_parquet(Path(data_dir) / FILTER_FUNNEL, index=False)
    print(f"[clean_options] wrote {len(pairs):,} pairs to {CLEAN_OPTION_PAIRS}")


if __name__ == "__main__":
    main()
