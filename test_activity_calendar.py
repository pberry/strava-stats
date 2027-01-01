"""Tests for week selection and date-range text."""
from datetime import date, datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from activity_calendar import requested_week, format_date_range

# 2027-01-01 is a Friday in ISO week 2026-W53
NEW_YEAR = date(2027, 1, 1)


@pytest.mark.parametrize('today, expected', [
    (date(2026, 3, 22), ('2026-03-16', '2026-03-22')),  # Sunday: this week
    (date(2026, 3, 23), ('2026-03-16', '2026-03-22')),  # Monday: last week
    (date(2026, 3, 24), ('2026-03-16', '2026-03-22')),  # Tuesday: last week
    (date(2026, 3, 25), ('2026-03-23', '2026-03-29')),  # Wednesday: this week
])
def test_plain_run_picks_the_week_by_weekday(today, expected):
    assert requested_week(today=today) == expected


def test_today_is_taken_from_pacific_time():
    # Tuesday 23:30 Pacific is already Wednesday in UTC
    late_tuesday = datetime(2026, 3, 24, 23, 30, tzinfo=ZoneInfo('America/Los_Angeles'))

    with patch('activity_calendar.time.time', return_value=late_tuesday.timestamp()):
        assert requested_week() == ('2026-03-16', '2026-03-22')


@pytest.mark.parametrize('week, expected', [
    (53, ('2026-12-28', '2027-01-03')),  # the week we are in
    (52, ('2026-12-21', '2026-12-27')),
    (1, ('2025-12-29', '2026-01-04')),  # 2027's week 1 has not started
])
def test_week_number_means_the_latest_such_week_that_has_started(week, expected):
    assert requested_week(week=week, today=NEW_YEAR) == expected


def test_week_53_reaches_back_to_a_year_that_had_one():
    assert requested_week(week=53, today=date(2026, 6, 1)) == ('2020-12-28', '2021-01-03')


def test_any_day_selects_the_week_containing_it():
    assert requested_week(day='2026-03-26', today=NEW_YEAR) == ('2026-03-23', '2026-03-29')


@pytest.mark.parametrize('kwargs, message', [
    ({'week': 0}, 'Week must be between 1 and 53'),
    ({'week': 54}, 'Week must be between 1 and 53'),
    ({'day': '2026-13-01'}, 'YYYY-MM-DD'),
    ({'day': 'monday'}, 'YYYY-MM-DD'),
])
def test_bad_input_is_explained(kwargs, message):
    with pytest.raises(ValueError, match=message):
        requested_week(today=NEW_YEAR, **kwargs)


@pytest.mark.parametrize('start, end, text', [
    ('2026-03-23', '2026-03-29', 'Mar 23-29, 2026'),
    ('2026-03-30', '2026-04-05', 'Mar 30 - Apr 5, 2026'),
    ('2026-12-28', '2027-01-03', 'Dec 28, 2026 - Jan 3, 2027'),
])
def test_date_range_text(start, end, text):
    assert format_date_range(start, end) == text
