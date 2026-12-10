# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.18.1
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # 01. A tour of the pipeline: from option quotes to risk-free rates
#
# This notebook walks through our replication of van Binsbergen, Diamond and
# Grotteria, "Risk-Free Interest Rates" (NBER WP 26138, 2019), one stage at a
# time. Each section reads a file the pipeline (`doit`) has already built in
# `DATA_DIR` and shows what it holds:
#
# 1. Why a box spread's price is a risk-free discount factor (synthetic example).
# 2. Cleaning the option quotes (`clean_options`, the filter funnel).
# 3. One day's cross-section: the box rate as a slope (`calc_box_rates`).
# 4. Box rates over time, and the convenience yield over Treasuries.
# 5. Table 7: do bid-ask spreads distort the estimated rates? (`calc_bidask`)
# 6. The extension: box rates at prices a trader can actually get.
#
# Rates are decimals, continuously compounded, on ACT/365 unless a label says
# otherwise.

# %%
import warnings

# Kaleido (plotly's static-image engine) warns that its version doesn't match
# plotly's. We never export static images here, and the warning prints the
# local path of the installed package, which must not end up on the published
# site. So hide it before plotly loads kaleido.
warnings.filterwarnings("ignore", category=UserWarning, module="kaleido")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import plotly.io as pio  # noqa: E402

# Without a renderer, a notebook run by nbconvert saves figures only as plotly
# JSON, which the ChartBook site (Sphinx with myst-nb) can't display.
# "notebook_connected" writes HTML that loads plotly.js from its CDN through
# require.js, which ChartBook's page template loads on every page. A plain
# <script> tag would not work there: with require.js on the page, plotly.js
# registers itself as a require.js module and never defines a global Plotly.
pio.renderers.default = "notebook_connected"

import calc_box_rates as cbr  # noqa: E402
import calc_tables as ct  # noqa: E402
from settings import REPLICATION_END, START_DATE, config  # noqa: E402

DATA_DIR = config("DATA_DIR")
pd.set_option("display.float_format", lambda x: f"{x:,.5f}")

# %% [markdown]
# ## 1. A box spread pays a fixed amount
#
# Buy a call and sell a put at strike $K_1$, sell a call and buy a put at
# $K_2 > K_1$. Whatever the index does, the position pays $K_2 - K_1$ at
# expiry. So its price today is $(K_2 - K_1)\,e^{-rT}$, and $r$ is a risk-free
# rate implied by option prices alone, with no Treasury in it.
#
# Equivalently, by put-call parity, $P - C = K e^{-rT} - S e^{-qT}$ at every
# strike: plotted against $K$, put minus call is a straight line whose slope is
# the discount factor $e^{-rT}$. The paper's estimators fit that slope across
# all strikes. Below, a synthetic chain priced at exactly 3% comes back as 3%.

# %%
r_true, q, spot, ttm = 0.03, 0.02, 4000.0, 1.0
strikes = np.arange(3000.0, 5001.0, 100.0)
put_minus_call = strikes * np.exp(-r_true * ttm) - spot * np.exp(-q * ttm)

rate = cbr.theil_sen_rate(strikes, put_minus_call, ttm)
fig = px.scatter(
    x=strikes,
    y=put_minus_call,
    labels={"x": "Strike K", "y": "Put minus call"},
    title=f"Synthetic chain at 3%: the slope gives r = {rate:.4%}",
)
fig.update_layout(template="plotly_white")
fig

# %% [markdown]
# ## 2. Cleaning the quotes
#
# `pull_optionmetrics` pulls SPX and DJX end-of-day quotes from OptionMetrics,
# one year at a time. `clean_options` keeps standard AM-settled contracts with
# 30 to 1278 days to expiry, both legs quoted with a positive bid below the ask,
# matched into call-put pairs, and at least 5 strikes per date and expiry. Each
# filter's rationale is in the `clean_options` docstring. The funnel shows how
# many quotes each filter keeps.

# %%
funnel = pd.read_parquet(DATA_DIR / "option_filter_funnel.parquet")
funnel["kept_pct"] = 100 * funnel["rows_out"] / funnel["rows_in"]
funnel

# %% [markdown]
# ## 3. One day's cross-section
#
# Here is a real day: SPX, the expiry closest to one year, on a date in the
# middle of the paper's sample. As in section 1, put minus call lines up
# against the strike, and the slope is the discount factor. `calc_box_rates`
# does this for every date, index and expiry with the paper's Theil-Sen
# estimator (the median of the slopes between every pair of strikes) and,
# as a diagnostic, OLS.

# %%
by_expiry = pd.read_parquet(DATA_DIR / "box_rates_by_expiry.parquet")
spx = by_expiry[(by_expiry["index"] == "SPX") & by_expiry["rate_ts"].notna()]
in_sample = spx[(spx["date"] >= START_DATE) & (spx["date"] <= REPLICATION_END)]
day = in_sample["date"].sort_values().iloc[len(in_sample) // 2]
one_day = in_sample[in_sample["date"] == day]
expiry = one_day.loc[(one_day["days"] - 365).abs().idxmin()]
expiry

# %%
chain = pd.read_parquet(
    DATA_DIR / "clean_option_pairs.parquet",
    filters=[
        ("date", "==", day),
        ("index", "==", "SPX"),
        ("exdate", "==", expiry["exdate"]),
    ],
).sort_values("strike")
chain["put_minus_call"] = chain["put_mid"] - chain["call_mid"]

fig = px.scatter(
    chain,
    x="strike",
    y="put_minus_call",
    labels={"strike": "Strike K", "put_minus_call": "Put minus call (mids)"},
    title=(
        f"SPX on {day:%Y-%m-%d}, expiry {expiry['exdate']:%Y-%m-%d}: "
        f"Theil-Sen rate {expiry['rate_ts']:.3%}, OLS R² {expiry['r2_ols']:.6f}"
    ),
)
fig.update_layout(template="plotly_white")
fig

# %% [markdown]
# ## 4. Box rates over time, and the convenience yield
#
# Each day's expiries are interpolated linearly to fixed tenors (6, 12, 18
# months, ...), never extrapolated (WP footnote 7). The paper's headline is
# the gap between the box rate and the Treasury yield of the same maturity
# (here the Gürkaynak-Sack-Wright curve): Treasuries yield less because
# investors pay for their safety and liquidity, a convenience yield of about
# 40bp over 2004-2018.

# %%
fixed = pd.read_parquet(DATA_DIR / "box_rates_fixed_tenor.parquet")
benchmarks = pd.read_parquet(DATA_DIR / "benchmark_rates.parquet")
tenor_m = 12
rates = pd.concat(
    [
        ct.series("box_spx", tenor_m, fixed, benchmarks).rename("SPX box"),
        ct.series("box_djx", tenor_m, fixed, benchmarks).rename("DJX box"),
        ct.series("gsw", tenor_m, fixed, benchmarks).rename("Treasury (GSW)"),
    ],
    axis=1,
)
fig = px.line(
    100 * rates,
    labels={"value": "Rate (%)", "date": "", "variable": ""},
    title="12-month rates",
)
fig.update_layout(template="plotly_white", hovermode="x unified")
fig

# %%
spread = (rates["SPX box"] - rates["Treasury (GSW)"]).dropna()
replication = ct.clip(spread, "replication")
pd.Series(
    {
        "ours, mean SPX box - GSW, 2004-2018 (bp)": 1e4 * replication.mean(),
        "days": len(replication),
    }
)

# %% [markdown]
# Table 1 sets ours beside the paper's numbers for every row; the replication
# tests in `test_replication.py` compare them with tolerances that were
# committed before any result existed.

# %% [markdown]
# ## 5. Table 7: do bid-ask spreads distort the rates?
#
# The box rates use mid quotes. If wide bid-ask spreads made mids unreliable,
# the less liquid DJX box rate would drift from the SPX one when spreads are
# wide. Table 7 checks: it regresses the daily 12-month DJX - SPX gap on the
# logs of the daily median relative spread, (ask - bid) / mid, of DJX calls,
# DJX puts, SPX calls and SPX puts (`calc_bidask`).
#
# The paper finds an R² of 4.2%: spreads explain little of the gap, so mids
# are fine. A coefficient of 0.00026 means that doubling a spread (ln 2 = 0.69)
# moves the gap by about 0.00026 x 0.69 = 1.8bp. Our t-statistics use
# Newey-West standard errors, because the daily gap is autocorrelated.

# %%
bidask = pd.read_parquet(DATA_DIR / "bidask_daily.parquet")
bidask["series"] = bidask["index"] + " " + bidask["cp"].map({"C": "call", "P": "put"})
fig = px.line(
    bidask.assign(spread_pct=100 * bidask["med_rel_spread"]),
    x="date",
    y="spread_pct",
    color="series",
    labels={"spread_pct": "Median (ask - bid) / mid (%)", "date": "", "series": ""},
    title="Daily median relative bid-ask spreads",
)
fig.update_layout(template="plotly_white", hovermode="x unified")
fig

# %%
frame = ct.table7_frame(fixed, bidask)
replication_frame = frame.loc[ct.clip(frame["gap"], "replication").index]
result = ct.table7_regression(replication_frame)
ours = ct.table7_numbers(result).set_index("stat")["value"]
paper7 = ct.paper_numbers(7).set_index("stat")["value"]
table7 = pd.DataFrame({"ours, 2004-2018": ours, "paper": paper7})
table7.loc["n_obs"] = [result["n_obs"], np.nan]
table7

# %% [markdown]
# ## 6. The extension: rates a trader can actually get
#
# Nobody trades at mids. A lender buys the box, paying the ask on the two legs
# bought and receiving the bid on the two sold, so the price is highest and the
# rate lowest (`rate_lend`). A borrower sells it at the opposite quotes and gets
# the highest rate (`rate_borrow`). The mid rate sits between them.
#
# The bid-ask cost is about the same for any box width, so narrow boxes carry a
# large cost per dollar. Real traders use wide boxes, so we keep strike pairs at
# least 20% wide relative to their strike level (about Cboe's 1000-point SPX
# boxes), with 10% and 30% as sensitivity checks; these thresholds were fixed
# before the first real run.
#
# The question: is the Treasury yield still below the rate a lender earns after
# paying these costs? If so, the convenience yield survives trading costs.

# %%
executable = pd.read_parquet(DATA_DIR / "box_executable_by_expiry.parquet")
ext = ct.with_treasury(ct.executable_fixed_tenor(executable), benchmarks)
ct.extension_summary(ext)

# %%
ct.treasury_summary(ext)

# %%
from calc_box_executable import MIN_REL_WIDTH_MAIN  # noqa: E402

main = ext[np.isclose(ext["min_rel_width"], MIN_REL_WIDTH_MAIN)]
spx_ext = main[main["index"] == "SPX"].sort_values("date")
fig = go.Figure()
for leg, color in ct.EXT_COLORS.items():
    fig.add_trace(
        go.Scatter(
            x=spx_ext["date"],
            y=100 * spx_ext[leg],
            name=leg,
            line={"color": color, "width": 1},
            fill="tonexty" if leg == "lend" else None,
            fillcolor="rgba(150,150,150,0.25)",
        )
    )
fig.add_trace(
    go.Scatter(
        x=spx_ext["date"],
        y=100 * spx_ext["gsw"],
        name="Treasury (GSW)",
        line={"color": "#1b7837", "width": 1, "dash": "dot"},
    )
)
fig.update_layout(
    title="SPX, 12 months: lending, mid and borrowing rates against the Treasury",
    yaxis_title="Rate (%)",
    template="plotly_white",
    hovermode="x unified",
)
fig

# %% [markdown]
# ## Where everything goes
#
# - Data, in `DATA_DIR`: `clean_option_pairs`, `box_rates_by_expiry`,
#   `box_rates_fixed_tenor`, `bidask_daily`, `box_executable_by_expiry`,
#   `benchmark_rates`, and the rest listed in `chartbook.toml`.
# - Tables, in `OUTPUT_DIR/tables`: `table_{N}.tex` for the report and
#   `table_{N}.parquet` for the replication tests, plus `extension.tex` and
#   `extension_vs_treasury.tex`.
# - The ChartBook site documents every dataframe and chart, with its sources.
