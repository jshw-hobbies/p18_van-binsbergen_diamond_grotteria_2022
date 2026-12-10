# Manually-Created Data

This folder is used to hold manually created data that cannot be easily replicated.
You may keep data here and keep it under version control if it is small enough.
Keeping this data under version control can provide some peace of mind
that the data is not inadvertently modified.
Also, keep in mind that Git LFS is a good option if the data is large.

## fomc_announcements.csv

One row per FOMC policy announcement from 2004-01-28 through 2025-07-30 (the last
scheduled meeting before `END_DATE`, 2025-08-29): 172 scheduled and 5 unscheduled rows.
Built by hand from public Federal Reserve pages and minutes; no vendor data.

| Column | Meaning |
|---|---|
| `date` | Calendar date of the announcement (`YYYY-MM-DD`). For a two-day meeting, the second day. |
| `time_et` | Time the statement was released, 24-hour `HH:MM`, **local US Eastern clock time** (EST or EDT as in force that day). Convert with `zoneinfo.ZoneInfo("America/New_York")` and the row's date, never with a fixed UTC offset. |
| `scheduled` | `True` for a regularly scheduled meeting, `False` for an intermeeting statement. |

### Release times

The release time changed over the sample, so `time_et` follows this rule for scheduled meetings:

| Period | `time_et` | Basis |
|---|---|---|
| 2004-01-28 to 2011-03-15 | 14:15 | Statements came out at, or a few minutes after, 2:15 pm (Lucca and Moench, NY Fed Staff Report 512). Nominal. |
| 2011-04-27 to 2012-12-12, meetings with a press conference | 12:20 to 12:35 | Actual release time on the Fed's "FOMC Briefing" page for each meeting: 12:30 on 2011-04-27, 2011-06-22, 2011-11-02 and 2012-12-12; 12:20 on 2012-01-25; 12:35 on 2012-04-25, 2012-06-20 and 2012-09-13. The minutes give 12:30 as the planned time for all of them, which was not always met. |
| 2011-04-27 to 2013-01-30, all other meetings | 14:15 | Planned time in the minutes (checked for 2012-03-13, 2012-08-01, 2012-10-24 and 2013-01-30); the 2011-09-21 release is reported at about 2:15 pm. Not checked individually for 2011-08-09 and 2011-12-13. |
| 2013-03-20 onward | 14:00 | Fed press release of 2013-03-13: every scheduled statement at 2 pm from the March 19-20, 2013 meeting. |

The 14:15 times are nominal, and planned times can miss by several minutes, as the
2012 press-conference meetings show. Use windows around `time_et` (the 10 minutes
before and 20 minutes after in `calc_fomc_surprises`), never an exact-minute match.

### Unscheduled rows

| Date | `time_et` | What it was | Time source |
|---|---|---|---|
| 2007-08-17 | 08:15 | FOMC statement that the downside risks to growth had "increased appreciably", released with the discount-rate cut (Fed release `monetary20070817b`). | CNBC, 2007-08-17 (secondary). |
| 2008-01-22 | 08:30 | 75 bp cut after the 2008-01-21 videoconference. | FOMC minutes of 2008-01-29/30: statement "to be released at 8:30 a.m." (primary). |
| 2008-10-08 | 07:00 | Coordinated 50 bp cut, after the 2008-10-07 call. | Fed release `monetary20081008a`: "For release at 7:00 a.m. EDT" (primary). |
| 2020-03-03 | 10:00 | 50 bp emergency cut. | "For release at 10:00 a.m. EST", as reproduced by fomcdiff.com (secondary). |
| 2020-03-15 | 17:00 | Cut to 0-0.25% and QE restart, announced on a Sunday. | "For release at 5:00 p.m. EDT", as reproduced by fomcdiff.com (secondary). |

**Inclusion rule.** An unscheduled row is an FOMC statement that states the Committee's
decision on the federal funds target or its policy stance. Releases that only authorize
liquidity facilities or swap lines are left out. These are judgment calls; add or drop a
row by hand if the team or the professor decides otherwise.

Considered and excluded:

- **2007-08-10** (planned for 09:15 per the FOMC call transcript): liquidity statement that restates the 5 1/4% target. The closest call; add `2007-08-10,09:15,False` to include it.
- **2010-05-09** (21:15, a Sunday; Fed release `monetary20100509a`) and **2010-05-10**: swap lines only.
- **2008 and 2009 swap-line releases** that the Fed titles "FOMC statement" (for example 2008-09-18, 2008-10-13, 2008-10-14, 2008-10-28 and 2009-04-06), and the 2008-03-11 liquidity announcement that followed the 2008-03-10 call.
- **2019-10-04**: unscheduled meeting with no statement of its own; the reserve-management decision was announced on 2019-10-11.
- **2020 notation-vote releases**: 2020-03-19 (swap lines, 09:00), 2020-03-23, 2020-03-31 and 2020-08-27 (strategy statement).
- **2025-08-22**: notation-vote Statement on Longer-Run Goals and Monetary Policy Strategy. It falls inside the sample window but is not a rate decision.
- **Calls with no immediate statement**, as far as could be told: for example 2007-12-06, 2008-01-09, 2009-06-03, 2010-10-15, 2011-08-01, 2013-10-16 and 2014-03-04.

The 2020-03-17/18 meeting was scheduled but cancelled, so 2020 has seven scheduled rows.

### Method and verification status

Dates were taken from the St. Louis Fed's FRASER index of FOMC meetings, which lists
every meeting and conference call, and cross-checked against the Fed's own minutes and
press releases. The index was wrong twice and was overruled: it lists the June 2010
meeting as June 23-24 (the Fed's minutes say June 22-23, so the row is 2010-06-23) and
the September 2013 meeting as September 18-19 (the Fed's release of projections says
September 17-18, so the row is 2013-09-18). Treat the index as a secondary source.

- **Times checked against a Fed page:** the eight press-conference meetings of 2011-2012, the 2008-10-08 release, the 2008-01-22 minutes, and the 2013-03-13 and 2020-01-29 releases.
- **Times taken from secondary sources:** 2007-08-17, 2020-03-03 and 2020-03-15.
- **Times not checked meeting by meeting:** the 14:15 rows before April 2011 and the 14:15 rows of 2011-2012 listed above.

### How the pipeline uses it

- `dodo.py` lists this file as a `file_dep` of `pull_databento` and `calc_fomc_surprises`, so editing a row reruns both tasks. Change it in a PR, not casually.
- Databento's CME data starts on 2010-06-06, so only the 123 rows from 2010-06-23 on can have intraday trades. The other 54 rows (including 2007-08-17, 2008-01-22 and 2008-10-08) need the Bloomberg daily series, and `pull_databento` should skip them rather than request an empty window.
- **2020-03-15 is a Sunday announced at 17:00 ET.** As we understand it, CME Globex reopens at 18:00 ET on Sundays, so there is no trade in the 10 minutes before the announcement and the intraday surprise is undefined. `calc_fomc_surprises` should drop that row with a logged reason or switch it to a daily measure. Check against the pulled trades.
- To use scheduled meetings only (for example in Table 9), filter on `scheduled`.

### Review checklist

1. Open the five unscheduled releases on federalreserve.gov and check date and time. Releases from 2011 on carry the time in the header; earlier ones do not, so use a contemporaneous news story.
2. Check at least one meeting per year against the Fed's FOMC calendar page (`https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm`).
3. Spot-check the press-conference rows of 2011-2012 on the Fed's briefing pages (for example `https://www.federalreserve.gov/monetarypolicy/fomcpresconf20120125.htm`, which says 12:20).
4. Run `uv run pytest src/test_fomc_calendar.py`. It checks structure, the number of meetings per year, the release-time rule and the five unscheduled rows. It cannot tell a correct date from a wrong one that keeps the weekday and spacing plausible, so the manual checks above matter.
