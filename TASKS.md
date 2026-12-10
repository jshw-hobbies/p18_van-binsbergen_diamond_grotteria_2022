# TASKS.md: who owns what, and what's left

Every Claude Code session in this repo loads this file, because `CLAUDE.md` imports it. It holds two
kinds of content:

- **Ownership and scope** don't change often. Change them by PR, as with `CLAUDE.md`.
- **Status** lines, marked *as of 2026-12-09*, are a snapshot. Check the live state with `gh pr list` and
  `gh issue list` before acting on one.

## For Claude: start here

1. **Find out whose session this is.** Run `gh api user --jq .login`, or `git config user.name`, and look
   the handle up in the owners table below.
2. **Mention pending reviews first.** If the user has reviews waiting
   (`gh pr list --search "review-requested:@me"`), say so at the start of the session. Reviews unblock
   everyone.
3. **Work on that person's domain.** Start with its remaining tasks below, then its issues
   (`gh issue list --label "domain A"`, and so on).
4. **Ask before touching another domain's module.** `CLAUDE.md`'s rules still apply, in particular: ask
   before connecting to WRDS, and keep the Databento cost guard.

## Deadlines

- **The code freeze is Thu 2026-12-10 at 2pm US Central.** The professor grades `main` as it stands then.
  He runs `doit` from a fresh clone, and he questions every member on every module.
- **Thu 2026-12-10 at 8am is a checkpoint.** Another member may pick up work that is still open then.

## Owners and review pairs

| Domain | Owner | GitHub | Reviewer |
|---|---|---|---|
| A. OptionMetrics box-rate panel | Joe | jshw-hobbies | Leila |
| B. Benchmark rates and the report | Adam | adamsun09 | Lamiya |
| C. Treasuries and monetary policy | Lamiya | lbadalova-un | Adam |
| D. Microstructure, the extension and ChartBook | Leila | lhuang28 | Joe |

The review pairs follow the dependencies: A with D, and B with C. `.github/CODEOWNERS` requests them
automatically. Ask your review partner first.

**Break glass:** time is short, so from **6pm US Central on Wed 2026-12-09** until the freeze, anyone
may review and approve anyone's PR, whatever the pairs. Branch protection accepts any one approval. After
6pm, if the user has time, Claude should suggest reviewing open PRs from any domain, not only their
partner's.

## How a PR merges

Branch protection applies to everyone, admins included:

- **What a PR needs:** one approval, a green `test` check, and a branch that is up to date with `main`.
- **A new push dismisses existing approvals,** and "Update branch" can too. So bring the branch up to
  date before asking for an approval, and don't push to an approved PR unless you must.
- **Stacked PRs:** if your PR is built on another open PR, say so at the top, e.g. "merge after #N".

## A. OptionMetrics box-rate panel (Joe)

**Scope:** the pulls, the filters and the estimator, for SPX and DJX.

- **Modules:**
  - `pull_optionmetrics` (#5), `clean_options` (#6), `calc_box_rates` (#7);
  - the synthetic 3% test (#4, written by Leila);
  - the paper values and tolerance tests for Tables 1, 3 and 4 (#1, #2).
- **Exhibits:** the box rows of Tables 1 and 3; Table 4 (DJX minus SPX); the filter-funnel table; the R²
  and coverage exhibit (#21).
- **Feeds** every other domain. `clean_option_pairs` feeds D, and `box_rates_fixed_tenor` feeds the tables
  of B, C and D.

**Status, as of 2026-12-09, 5:30pm:**

- On `main`:
  - `pull_optionmetrics` (#29), the paper values and tolerances (#33), `clean_options` (#34),
    `calc_box_rates` (#36) and the synthetic test (#30);
  - in `calc_tables`, Tables 1, 3 and 4, the filter funnel, the R² and coverage exhibit, the quote-rule
    robustness table and the box against zero-curve check (#40, #43, #47).
- Results: Tables 3 and 4 pass every replication test. In Table 1, the box and GSW rows pass.
- Domain A's report text is in #48, which goes into #44.

**Remaining:**

- [x] Get #33, #34 and #36 merged, with #30.
- [x] In `calc_tables`: Tables 1, 3 and 4, the filter funnel, the R² exhibit, the quote rule and the
      zero-curve check.
- [x] Table 3 in `default_tasks`.
- [ ] Domain A's report text (#48).
- [ ] Table 1's OIS and LIBOR rows are benchmark rows, so they're now B's (see below).

## B. Benchmark rates and the report (Adam)

**Scope:** GSW, the OptionMetrics zero curve, FRED, Bloomberg, and futures-implied OIS and SOFR.

- **Modules:** `pull_zerocd` (#8), `pull_gsw` (#9), `pull_fred` (#10), `calc_benchmarks` (#11).
- **Exhibits:**
  - the benchmark rows of Tables 1 to 3, which is all of Table 2;
  - the 2020–2023 update story;
  - three validation exhibits (#21): GSW against FRED constant-maturity yields, `ZQ` against Bloomberg
    OIS, and `GE` against `zerocd`.
- **Also owns** the LaTeX report (#20).
- **Depends on** C's `pull_databento` for the futures-implied rates.

**Status, as of 2026-12-09, 9:30pm:**

- On `main`: `pull_zerocd`, `pull_gsw`, `pull_fred` and `calc_benchmarks` (#24–#28, #26); the report
  (#44, with domain A's text from #48); Table 2 (#52). `pull_zerocd` has run on real data (for #43).
- Table 2: the box and GSW rows pass their replication tests; OIS and GC repo are n/a (no Bloomberg).
- Table 1: the box and GSW rows pass. The 10 OIS tests fail for lack of data, and the 5 LIBOR tests fail
  because our LIBOR is the OptionMetrics zero curve. Both are deviations in the README and the report.
- **Bloomberg is not being pulled** (team decision, 2026-12-09). OIS and GC repo are reported as n/a; OIS
  gets a futures-implied stand-in from 2010. LIBOR (the OptionMetrics zero curve) is a deviation.
- Validation: GSW against constant-maturity Treasuries is in the PR from `adamsun09/gsw-vs-cmt`. `ZQ`
  against Bloomberg OIS is dropped (no Bloomberg). `GE` against `zerocd` is not started.

**Remaining:**

- [x] Get #24–#28 reviewed and merged.
- [x] Run `pull_zerocd` on real data.
- [x] In `calc_tables`: Table 2 (#52).
- [x] The README's LIBOR and OIS/GC repo deviations (#44).
- [x] The LaTeX report (#20, #44): every number through `\input`; deviations matching the README; the
      update narrative (the 2020 dash for cash, the 2022–23 hikes, the 2023 debt ceiling).
- [ ] The GSW against constant-maturity validation exhibit (PR from `adamsun09/gsw-vs-cmt`).
- [ ] Table 1's futures-implied OIS row (`zq_implied`, from `futures_daily`): its own labelled row, from
      2010, untested, since the paper's numbers start in 2004. In progress.
- [ ] The team's decision on how failing replication tests affect `doit`; then `calc_tables:table_1` and
      `calc_tables:table_2` join `default_tasks`.
- [ ] If there's time: `GE` against `zerocd`.

## C. Treasuries and monetary policy (Lamiya)

**Scope:** CRSP Treasuries, the FOMC calendar, fed funds surprises, and the shared Databento pull.

- **Modules:** the FOMC calendar (#3), `pull_databento` (#12), `pull_crsp_treasury` (#13),
  `calc_fomc_surprises` (#14), `calc_treasury_arbitrage` (#15).
- **Exhibits:**
  - Table 9, yields around FOMC announcements;
  - Table 11, the Treasury arbitrage spreads;
  - one validation exhibit (#21): intraday against daily FOMC surprises, 2010–2018.
- **Also owns** CI (`.github/workflows/`).
- **Feeds** B, with the daily futures bars from `pull_databento`.

**Status, as of 2026-12-09, 2pm:**

- The FOMC calendar (#35) and `pull_databento` (#39) are open and waiting for review.
- `pull_crsp_treasury`, `calc_fomc_surprises` and `calc_treasury_arbitrage` haven't been started.

**Remaining:**

- [ ] Get #35 merged.
- [ ] `pull_databento`:
  - every request goes through `assert_query_is_free`, unchanged (`CLAUDE.md` rule 4);
  - event windows only;
  - a test across a daylight-saving change.
- [ ] `pull_crsp_treasury`, including bills. It connects to WRDS, so ask the human first.
- [ ] `calc_fomc_surprises` and Table 9. Daily surprises before 2010-06 need Bloomberg `FF1` and `FF2`.
- [ ] `calc_treasury_arbitrage` and Table 11. STRIPS aren't in CRSP, so either use Bloomberg or drop them.
- [ ] Given the freeze, agree with the team which of these to cut if they can't all be done.

## D. Microstructure, the extension and ChartBook (Leila)

**Scope:** bid-ask spreads, executable box rates (the extension), and the site.

- **Modules:** `calc_bidask` (#16), `calc_box_executable` (the extension, #17).
- **Exhibits:** Table 7, how bid-ask spreads affect the estimated rates; the extension's table and chart.
- **Also owns** the ChartBook site, the notebook walkthrough and GitHub Pages (#18).

**Status, as of 2026-12-09, 2pm:**

- The synthetic test (#30), `calc_bidask` (#31) and the extension (#32) are merged.
- The Table 7 paper values (#38) are approved, but behind `main`.

**Remaining:**

- [x] Merge #31 and #32.
- [ ] Merge #38 (click "Update branch" first).
- [ ] #32's follow-ups:
  - fix the `rate_mid` docstring;
  - add the module and its output to `CLAUDE.md`'s module map and data contracts;
  - add a `chartbook.toml` entry.
- [ ] In `calc_tables`: Table 7, and the extension's table and chart.
- [ ] Confirm the extension's scope with the professor (#17).
- [ ] The ChartBook site, the notebook tour and `doit publish` (#18). Check the HTML for local `C:\...`
      paths before publishing.

## Shared

- [ ] `calc_tables` (#19): each owner adds their own tables. Tables 1, 3 and 4, the filter funnel and the
      R² exhibit are done (domain A). To add a table:
  - write a builder in `calc_tables.BUILDERS`;
  - add a line to `TABLE_TASKS` in `dodo.py`, which makes a `doit calc_tables:<name>` subtask;
  - once its inputs are on `main`, add the subtask to `default_tasks`;
  - for a table in `paper_values.py`, `summarize` and `write_paper_table` already write
    `table_{N}.parquet`, which `test_replication.py` reads, and a `.tex` with ours beside the paper's.
- [ ] The report (#20), led by B: each owner writes the section on their own domain.
- [ ] A fresh-clone run (#23): someone clones `main` into a new folder, runs `uv sync` and `uv run doit`,
      and fixes every manual step the README doesn't cover.
- [ ] Meeting prep: every member is questioned on every module, so read the other domains' PRs.
