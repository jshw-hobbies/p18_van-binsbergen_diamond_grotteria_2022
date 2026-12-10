"""Validation tests for data_manual/fomc_announcements.csv.

These tests need no credentials. They check the hand-built calendar against facts
written down independently of the CSV (the number of meetings per year, the known
unscheduled statements and the history of the statement release time), so a typo in
a date or a time fails here instead of flowing into the FOMC surprises.

The tolerances are exact on purpose: a calendar has no sampling noise, so any
difference is an error.
"""

import csv
from collections import Counter
from datetime import date, datetime

from settings import END_DATE, START_DATE, config

CSV_PATH = config("MANUAL_DATA_DIR") / "fomc_announcements.csv"

SAMPLE_START = date.fromisoformat(START_DATE)
SAMPLE_END = date.fromisoformat(END_DATE)

# Regularly scheduled meetings per year: eight, except 2020 (the March 17-18 meeting
# was cancelled and replaced by the unscheduled March 15 action) and 2025 (the sample
# ends on END_DATE, after the July 29-30 meeting).
EXPECTED_SCHEDULED_PER_YEAR = {y: 8 for y in range(2004, 2025)}
EXPECTED_SCHEDULED_PER_YEAR[2020] = 7
EXPECTED_SCHEDULED_PER_YEAR[2025] = 5

# Unscheduled FOMC statements: date -> release time (US Eastern).
EXPECTED_UNSCHEDULED = {
    date(2007, 8, 17): "08:15",
    date(2008, 1, 22): "08:30",
    date(2008, 10, 8): "07:00",
    date(2020, 3, 3): "10:00",
    date(2020, 3, 15): "17:00",
}

# Meetings with a chair press conference between April 2011 and December 2012: the
# statement came out before noon. Actual release times, from the "FOMC Briefing"
# page of each meeting on federalreserve.gov (the minutes give 12:30 as the planned
# time for all of them).
PRESS_CONFERENCE_TIMES = {
    date(2011, 4, 27): "12:30",
    date(2011, 6, 22): "12:30",
    date(2011, 11, 2): "12:30",
    date(2012, 1, 25): "12:20",
    date(2012, 4, 25): "12:35",
    date(2012, 6, 20): "12:35",
    date(2012, 9, 13): "12:35",
    date(2012, 12, 12): "12:30",
}


def _load():
    """Read the calendar as a list of dicts with typed values."""
    with CSV_PATH.open(newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == ["date", "time_et", "scheduled"]
        return [
            {
                "date": datetime.strptime(r["date"], "%Y-%m-%d").date(),
                "time_et": r["time_et"],
                "scheduled": {"True": True, "False": False}[r["scheduled"]],
            }
            for r in reader
        ]


def _expected_scheduled_time(d: date) -> str:
    """The documented release time of a scheduled statement on day d.

    From the March 19-20, 2013 meeting on, every statement is at 2:00 pm. Before
    that, the press-conference meetings of 2011-2012 have their own times, and every
    other meeting is at about 2:15 pm.
    """
    if d >= date(2013, 3, 20):
        return "14:00"
    return PRESS_CONFERENCE_TIMES.get(d, "14:15")


def test_sorted_unique_and_in_sample():
    """Rows are in date order, one per day, and inside START_DATE to END_DATE."""
    dates = [r["date"] for r in _load()]
    assert dates == sorted(dates)
    assert len(dates) == len(set(dates))
    assert SAMPLE_START <= dates[0]
    assert dates[-1] <= SAMPLE_END


def test_times_are_valid_24h_strings():
    """Every time_et parses as HH:MM."""
    for r in _load():
        datetime.strptime(r["time_et"], "%H:%M")  # raises on a malformed time


def test_scheduled_meetings_per_year():
    """Each year has the number of scheduled meetings the Fed held."""
    counts = Counter(r["date"].year for r in _load() if r["scheduled"])
    assert dict(counts) == EXPECTED_SCHEDULED_PER_YEAR


def test_scheduled_rows_are_weekdays_with_the_documented_release_time():
    """Scheduled rows fall on weekdays and carry the release time of their period."""
    for r in _load():
        if r["scheduled"]:
            assert r["date"].weekday() < 5, r
            assert r["time_et"] == _expected_scheduled_time(r["date"]), r


def test_spacing_between_scheduled_meetings():
    """Consecutive scheduled meetings are 4 to 14 weeks apart, which catches a typo
    in a month or a day that still gives a weekday."""
    sched = [r["date"] for r in _load() if r["scheduled"]]
    gaps = [(b - a).days for a, b in zip(sched, sched[1:])]
    assert min(gaps) >= 28, "two scheduled meetings less than four weeks apart"
    assert max(gaps) <= 100, "more than 100 days between scheduled meetings"


def test_unscheduled_rows_match_the_known_statements_exactly():
    """The unscheduled rows are exactly the five documented in data_README.md."""
    got = {r["date"]: r["time_et"] for r in _load() if not r["scheduled"]}
    assert got == EXPECTED_UNSCHEDULED


def test_only_the_march_2020_emergency_action_is_on_a_weekend():
    """The only weekend row is the Sunday 2020-03-15 action."""
    weekend = [r["date"] for r in _load() if r["date"].weekday() >= 5]
    assert weekend == [date(2020, 3, 15)]
