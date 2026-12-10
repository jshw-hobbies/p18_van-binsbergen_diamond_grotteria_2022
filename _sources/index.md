# finm32800_p18 Risk-Free Interest Rates


```{raw} html
<p class="cb-freshness">Code updated <time class="cb-relative-time" datetime="2026-12-10T17:37:13+00:00" title="2026-12-10 17:37 UTC">2026-12-10</time></p>
```


Last updated: {sub-ref}`today`



```{toctree}
:maxdepth: 1
:caption: Project Notes

project_overview
```



## Table of Contents

```{toctree}
:maxdepth: 1
:caption: Notebooks 📖
01. A tour of the pipeline: from option quotes to risk-free rates <cb/notebooks/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/01_pipeline_tour>
```



```{toctree}
:maxdepth: 1
:caption: Pipeline Charts 📈
cb/charts.md
```

```{postlist}
:format: "{title}"
```


```{toctree}
:maxdepth: 1
:caption: Pipeline Dataframes 📊
cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/benchmark_rates.md
cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/bidask_daily.md
cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_executable_by_expiry.md
cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_by_expiry.md
cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_fixed_tenor.md
cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises.md
cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises_overlap.md
cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/treasury_spreads.md
```









## Pipeline Specs
| Pipeline Name                   | finm32800_p18 Risk-Free Interest Rates                       |
|---------------------------------|--------------------------------------------------------|
| Pipeline ID                     | [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022](./index.md)              |
| Maintainer                      | Joe, Leila, Adam, Lamiya               |
| Contributors                    | Joe, Leila, Adam, Lamiya |
| Repository                     | https://github.com/jshw-hobbies/p18_van-binsbergen_diamond_grotteria_2022                  |
| Date of Last Code Update        | 2026-12-10 17:37:13 UTC           |
| OS Compatibility                | Windows, Linux, macOS |
| Linked Dataframes               |  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:benchmark_rates](cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/benchmark_rates.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:bidask_daily](cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/bidask_daily.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_executable_by_expiry](cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_executable_by_expiry.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_by_expiry](cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_by_expiry.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:box_rates_fixed_tenor](cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/box_rates_fixed_tenor.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises](cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:fomc_surprises_overlap](cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/fomc_surprises_overlap.md)<br>  [jshw-hobbies/p18_van_binsbergen_diamond_grotteria_2022:treasury_spreads](cb/dataframes/jshw-hobbies--p18_van_binsbergen_diamond_grotteria_2022/treasury_spreads.md)<br>  |


**Build Commands:**
```
doit
```


FINM 32800 final project P18, University of Chicago.

> **Status (10 December 2026): final version for the course.** With WRDS and
> Databento credentials (see [Prerequisites](#prerequisites)), `uv run doit` builds
> everything from a fresh clone: the data pulls, the cleaned option panel, the box
> rates, the benchmarks, the tables, the LaTeX report (`reports/report.pdf`) and the
> ChartBook site. Some replication tests fail by design, where our data differ from
> the paper's. They are reported, not hidden (see [Run](#run) and
> [Deviations from the paper](#deviations-from-the-paper)).

## Summary

A box spread combines four SPX (or DJX) options so that it pays a fixed amount at
expiry, whatever the index does. Its price is therefore a risk-free discount factor,
and the rate it implies carries no convenience yield. The paper estimates these box
rates and compares them with Treasury, OIS, LIBOR and repo rates. The gap between the
box rate and the Treasury yield measures the convenience yield on Treasuries: about
40 basis points in the paper.

We replicate the paper's main tables with end-of-day OptionMetrics quotes, extend them
to the latest date available, and add one extension.

## The paper

Jules H. van Binsbergen, William F. Diamond and Marco Grotteria, "Risk-free interest
rates", *Journal of Financial Economics* 143 (2022), 1–29.

We work from the working-paper version, [NBER Working Paper 26138](https://www.nber.org/papers/w26138)
(August 2019). Table numbers here follow it; the JFE version numbers its tables
differently.

## What we replicate

The replication sample runs from 2004-01-01 to 2018-12-31. The update repeats the
same exhibits through 2025-08-29, the last date of OptionMetrics on WRDS as of
November 2026.

| Exhibit (WP numbering) | Content |
|---|---|
| Table 1 | SPX box rates at 6, 12 and 18 months, against LIBOR, Treasury (GSW) and OIS rates |
| Table 2 | 3-month rates: box, Treasury, OIS and GC repo |
| Table 3 | DJX box rates against Treasury yields |
| Table 4 | DJX minus SPX box rates: mean, standard deviation and AR(1) |
| Table 7 | The DJX minus SPX spread regressed on log bid-ask spreads |
| Table 9 | Responses of box and Treasury rates to FOMC policy surprises (not built; see the deviations below) |
| Table 11 | Treasury market spreads: 6-month, on-the-run, and notes vs bonds |

## Setup and running

### Prerequisites

- [uv](https://docs.astral.sh/uv/) and git. uv installs Python 3.12 (pinned in
  `.python-version`) and the exact package versions in `uv.lock`.
- A LaTeX distribution with `xelatex` and `latexmk` (TeX Live, MiKTeX or TinyTeX).
  TinyTeX needs these extra packages:

  ```
  tlmgr install preprint accents adjustbox collectbox appendix appendixnumberbeamer bbm bbm-macros cancel caption ccicons jknapltx bbold bbold-type1 rsfs mathtools pbox pdflscape pgfplots placeins setspace silence siunitx soul tabulary threeparttable tocbibind todonotes xargs xkeyval beamer translator beamertheme-metropolis pgfopts
  ```

- For the data pulls:
  - a **WRDS** account with OptionMetrics and CRSP. Set up a `pgpass` file so that
    the pulls run without a password prompt. Each connection sends a Duo push;
  - a **Databento** API key (the course subscription). The pulls use only free CME
    data and check the cost before every request.

### Run

```
git clone https://github.com/jshw-hobbies/p18_van-binsbergen_diamond_grotteria_2022.git
cd p18_van-binsbergen_diamond_grotteria_2022
uv sync
cp .env.example .env        # on Windows: copy .env.example .env
```

Fill in `WRDS_USERNAME` and `DATABENTO_API_KEY` in `.env`, then run:

```
uv run doit
```

`doit` reruns only the tasks whose inputs changed. Its last step runs the tests.
A failing unit test stops `doit`. The replication tests (`src/test_replication.py`,
our tables against the paper's numbers) run separately and never stop it: some fail
by design (see the deviations below), and a failure is a finding to report. Their
failures are listed at the end of the run and saved to
`_output/replication_results.xml`.

Other commands:

```
uv run doit list         # list every task in the pipeline
uv run doit <task>       # run one task, e.g. uv run doit pull_gsw
uv run pytest            # run the tests that need no credentials
uv run pytest -m wrds    # run the tests that connect to WRDS (one Duo push each)
uv run ruff check .      # lint
```

The sample dates, security IDs and tenors are committed constants in
`src/settings.py`, not `.env` settings, so the same commit gives the same results on
every machine. `.env` holds only credentials and, optionally, `DATA_DIR`.

### Outputs

- `_data/`: pulled and cleaned data (gitignored).
- `_output/tables/`: the tables, as LaTeX files.
- `reports/`: the LaTeX report and its PDF.
- `docs/`: the ChartBook site.

## Data sources

| Source | Data | Access | Used for |
|---|---|---|---|
| OptionMetrics IvyDB US (WRDS) | SPX (secid 108105) and DJX (secid 102456) option quotes; the zero-coupon curve `zerocd` | WRDS | Box rates; LIBOR-implied benchmark |
| Federal Reserve: Gürkaynak, Sack and Wright (2007) | Treasury zero-coupon yields and Svensson parameters | Free | Government benchmark; model yields for Table 11 |
| FRED | SOFR, BGCR, TGCR, T-bill and constant-maturity Treasury yields | Free | Benchmarks, especially after 2018 |
| CRSP Treasury (WRDS) | Daily Treasury quotes and issue information | WRDS | Table 11 |
| Databento, CME Globex | Fed funds (`ZQ`), SOFR (`SR1`, `SR3`) and Eurodollar (`GE`) futures; `ZQ` trades around FOMC announcements | Course key, free | Futures-implied rates; FOMC surprises from 2010 |
| Bloomberg (manual export) | OIS; GC repo before 2018 | Lab terminal | Benchmarks where no free source exists |
| `data_manual/fomc_announcements.csv` | FOMC announcement dates and times | Hand-built | FOMC surprises (Table 9 is not built) |

Raw Bloomberg data is copyrighted and never goes into git. The exports go to
`DATA_DIR/manual/`, and the pipeline treats them as optional.

## Deviations from the paper

- **End-of-day quotes instead of minute-level ones.** The paper estimates a box rate
  every minute from CBOE quotes and takes the daily median. We use OptionMetrics'
  end-of-day quotes, so our rates are noisier day to day.
- **AM-settled SPX options only.** The paper uses every CBOE quote and doesn't say
  how it treated the PM-settled SPXW options. We keep the AM-settled ones, so that
  a box never mixes two settlement prices. PM-settled options grew after 2014,
  mostly at short maturities: through 2018 they carry at most 18% of SPX volume
  at 4 to 10 months and 5% at 10 to 20 months, but up to 39% at 1 to 4 months.
  DJX options are all AM-settled.
- **A few minimal filters of our own.** Besides the paper's 30-day minimum
  maturity, we drop quotes without a positive bid below the ask, expiries with
  fewer than 5 strikes, and maturities beyond 1278 days, the longest any of our
  tenors can use. As in the paper, there is no spread filter; the paper's quote
  rule for Nikkei options (ask at most 1.5 times the bid) is a robustness check.
  The filter funnel and each filter's rationale are in `src/clean_options.py`.
- **CRSP instead of GovPX** for the Treasury spreads in Table 11. STRIPS are not in
  CRSP.
- **Table 9 is not built.** Its minute-level windows around each FOMC announcement
  need intraday option quotes, and OptionMetrics is end-of-day only. A daily version
  would be a different exhibit, so it is left as an extension. The FOMC surprises
  it would use are built (see below).
- **FOMC surprises start in June 2010.** The surprises come from Databento's fed funds
  futures, which start in June 2010, so every announcement before 2010-06-23 is left
  out and the surprise series has no pre-2010 sample. The file holds 123 announcements, from
  2010-06-23 to 2025-07-30: 115 use the paper's intraday window and 8 use a daily
  change instead. No Bloomberg data is used (see the Bloomberg entry below).
- **Futures-implied stand-ins.** From 2010, rates implied by fed funds futures stand
  in for OIS where Bloomberg data is missing. Futures are not swaps: they settle on a
  monthly average rate and carry a small convexity bias.
- **No Bloomberg data: OIS and GC repo are n/a.** The paper's OIS and GC repo rates
  come from Bloomberg. Vendor data cannot be committed, so a fresh clone could not
  rebuild them; we leave those rows of Tables 1 and 2 empty and show the paper's
  values beside them. Their replication tests fail as a result.
- **LIBOR from the OptionMetrics zero curve.** The paper's LIBOR rows are LIBOR
  quotes. We use OptionMetrics' zero-coupon curve (`zerocd`), which is built from
  LIBOR deposits and Eurodollar futures. At 6 and 12 months it sits below the paper's
  LIBOR, so the LIBOR rows of Table 1 miss the paper's values and their replication
  tests fail (#43). Bloomberg's 6- and 12-month LIBOR (`US0006M`, `US0012M`) would
  close the gap.
- **The update uses SOFR**, because LIBOR ended in 2023.
- **Table 11 builds one of the paper's five spreads.** Only the 6-month Treasury
  spread is built, from CRSP quotes: a note or bond with 30 to 180 days left has one
  cash flow left, so its yield needs no model, and it is paired with the bills that
  mature the same day. The on-the-run and notes-versus-bonds spreads need the GSW
  model yield and are not built; STRIPS are not in CRSP. Matching on the exact
  maturity date leaves a median day with about 3 pairs (2005 has only 103 days). The
  table shows the paper's five rows beside ours, with n/a for the four we do not
  build. Over 2004 to 2018 our 6-month mean is 3.58bp against the paper's 6.44bp
  (44% lower) and our standard deviation is 6.50bp against 6.95bp. In 2004 to 2006 the
  average day has only 1.0, 1.4 and 2.0 note-bill pairs, and 2005 has a spread on only
  103 of 250 days. The paper's text defines this spread as we do: notes and bonds
  against bills that mature on the same date, both as continuously compounded yields,
  with a daily median. In a one-off diagnostic that is not part of the pipeline we tried
  the choices open to us: the mean instead of the median of the day's pairs (+0.03bp),
  other maturity windows (-0.5 to +0.3bp), and dropping our 30-day floor, which the
  paper's text does not mention. A lower floor raises the mean (3.76bp at 21 days,
  5.69bp at 1 day) but also the standard deviation (7.17bp and 22.14bp, against the
  paper's 6.95bp), because end-of-day quotes close to maturity give some pair spreads of
  several hundred basis points. None of the settings we tried reproduces both the
  paper's mean and its standard deviation, so we keep the 30-day floor and report the
  gap. The remaining difference we know of is the data: the paper uses GovPX and we use
  CRSP end-of-day quotes. The replication tests for the four unbuilt rows fail by design, as for OIS in Table 1;
  `doit` lists these failures and carries on.
- **Futures contract labels are checked only through 2025-08-29.** A futures symbol is
  reused ten years on, so `contract_month` has to decide which contract a bar belongs
  to. GE needed a fix (#58): its successor starts trading a week or two after the old
  contract expires. In ZQ, SR1 and SR3 the largest day-to-day move within one label is
  2.00, 1.23 and 1.06 points, far below the 3 to 5 points GE showed before the fix, so
  we found no relisting there. We have not checked CME's listing schedule after the
  sample ends; extending the sample needs the same check.

## Extension

**Question.** The paper prices box spreads at mid quotes, at which nobody can trade.
Can its convenience yield actually be earned after trading costs? We never got an
answer from the professor on scope, so we went with the team's plan.

**Method** (`src/calc_box_executable.py`, tables and chart in `src/calc_tables.py`):

- Every strike pair is priced at executable quotes. Lending means buying the box:
  pay the ask on the legs you buy and get the bid on the legs you sell, which gives
  the lowest rate. Borrowing means selling the box, which gives the highest rate.
  The mid rate lies between them.
- A pair whose price is not positive counts as an infinite rate, so it is not
  dropped from the median.
- The four legs' spreads cost about the same whatever the box's width, so narrow
  boxes overstate the cost per dollar. Only pairs at least 20% of the strike level
  wide count, about Cboe's 1000-point SPX boxes; 10% and 30% are sensitivity
  checks. Each date and expiry needs at least five pairs. These thresholds were
  committed before any run on real data.
- Each leg's median rate is interpolated to 12 months like the mid rates, then
  compared with the 12-month GSW Treasury yield.

**Result.** No. On these wide pairs, the mid-quote convenience yield is close to the
paper's. But the lending rate is below the Treasury yield on average at every width,
for both indices, in both samples, and above it on only a small share of SPX days
and no DJX day. DJX's trading costs are far larger than SPX's. The numbers are in
`_output/tables/extension.tex` and `extension_vs_treasury.tex`, and in the report's
extension section; the chart is `_output/extension_band_12m.html`.

**Caveats.** Our lending rate is a lower bound: it trades each of the four legs
separately at the quoted price, while boxes usually trade as one package order that
can fill inside the combined spread. We did not use Cboe's box spread quotes or the
BOXX ETF, which were candidates in the original plan.

**Run it:** `doit calc_box_executable calc_tables:extension` (both are in
`default_tasks`).

## Repository layout

- `src/`: the code. `settings.py` holds the paths and committed constants. The
  modules follow the stages `pull_*` (raw data), `clean_*` (tidy data), `calc_*`
  (analysis) and `calc_tables` (LaTeX tables).
- `dodo.py`: the pipeline. Every task declares its inputs and outputs.
- `data_manual/`: small hand-made inputs that are committed, such as the FOMC calendar.
- `reports/`: the LaTeX report.
- `docs_src/` and `chartbook.toml`: the ChartBook site.

## Team and domains

Joe, Leila, Adam and Lamiya. Each member owns one data domain, from the pull to
the tables, and reviews another domain's pull requests. The review pairs follow
the dependencies: A with D, and B with C. Break glass: from 6pm US Central on
Wed 2026-12-09 until the code freeze, anyone may review anyone's pull request,
because time is short.

| Domain | Owner (GitHub) | Modules | Exhibits and other work | Reviewer |
|---|---|---|---|---|
| A. OptionMetrics box-rate panel | Joe (jshw-hobbies) | `pull_optionmetrics`, `clean_options`, `calc_box_rates` | box rows of Tables 1 and 3; Table 4; the filter-funnel table; the options checks | Leila |
| B. Benchmark rates | Adam (adamsun09) | `pull_zerocd`, `pull_gsw`, `pull_fred`, `calc_benchmarks` | benchmark rows of Tables 1 to 3; the 2020–2023 update; the LaTeX report | Lamiya |
| C. Treasuries and monetary policy | Lamiya (lbadalova-un) | the FOMC calendar, `pull_databento`, `pull_crsp_treasury`, `calc_fomc_surprises`, `calc_treasury_arbitrage` | Tables 9 and 11; CI | Adam |
| D. Microstructure and the extension | Leila (lhuang28) | `calc_bidask`, `calc_box_executable` | Table 7; the extension; the ChartBook site and the notebook walkthrough | Joe |

We split the work by data domain, not by asset class or by function:

- **Not by asset class:** SPX and DJX use the same code with a different
  security ID, so one person would duplicate the other's work.
- **Not by function** (cleaning, analysis, front end): that makes a chain in
  which the person cleaning the data blocks everyone, and whoever does the front
  end has the hardest time at the defense.

[`.github/CODEOWNERS`](.github/CODEOWNERS) asks each domain's owner and reviewer
to review changes to its files. [`TASKS.md`](TASKS.md) lists each domain's
issues and remaining tasks.

The team's working rules, which Claude Code sessions in this repo also follow, are in
[`CLAUDE.md`](https://github.com/jshw-hobbies/p18_van-binsbergen_diamond_grotteria_2022/blob/main/CLAUDE.md).
Every change goes through a pull request with the checklist in
[`.github/PULL_REQUEST_TEMPLATE.md`](https://github.com/jshw-hobbies/p18_van-binsbergen_diamond_grotteria_2022/blob/main/.github/PULL_REQUEST_TEMPLATE.md).
