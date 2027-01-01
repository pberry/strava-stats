"""What today is, which week was asked for, and how to write a date range.

Weeks run Monday to Sunday and are numbered by the ISO calendar. Dates are
'YYYY-MM-DD' strings.
"""
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

# Only used to decide what "today" is. An activity's own date comes from Strava.
HOME_TIMEZONE = ZoneInfo('America/Los_Angeles')


def current_date():
    """Return today's date in the home timezone."""
    return datetime.fromtimestamp(time.time(), tz=HOME_TIMEZONE).date()


def requested_week(week=None, day=None, today=None):
    """Return (monday, sunday) for the week asked for.

    day selects the week containing that date. week selects the most recent
    ISO week of that number that has started. With neither, Monday and Tuesday
    select last week and other days the current one.

    Raises ValueError for a week number or date that makes no sense.
    """
    today = today or current_date()

    if day is not None:
        try:
            chosen = datetime.strptime(day, '%Y-%m-%d').date()
        except ValueError:
            raise ValueError(f"Date must be YYYY-MM-DD, got '{day}'")
    elif week is not None:
        chosen = _latest_monday_of_week(week, today)
    elif today.weekday() < 2:
        chosen = today - timedelta(days=7)
    else:
        chosen = today

    monday = chosen - timedelta(days=chosen.weekday())
    return (monday.isoformat(), (monday + timedelta(days=6)).isoformat())


def _latest_monday_of_week(week, today):
    if not 1 <= week <= 53:
        raise ValueError(f"Week must be between 1 and 53, got {week}")

    year = today.isocalendar()[0]
    while True:
        try:
            monday = date.fromisocalendar(year, week, 1)
        except ValueError:
            monday = None  # this year has no week 53
        if monday and monday <= today:
            return monday
        year -= 1


def format_date_range(start_date, end_date):
    """Return text such as 'Mar 23-29, 2026' for a date range."""
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if start.year != end.year:
        return f"{start:%b} {start.day}, {start.year} - {end:%b} {end.day}, {end.year}"
    if start.month != end.month:
        return f"{start:%b} {start.day} - {end:%b} {end.day}, {end.year}"
    return f"{start:%b} {start.day}-{end.day}, {end.year}"
