"""Build the weekly report: one week's activities as a post."""
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from html import escape

from activity_calendar import format_date_range
from database import get_individual_activities

METERS_PER_MILE = 1609.34
METERS_TO_FEET = 3.281

# Types that take an "s"; any other type reads the same in the plural
PLURALS = {
    'Run': 'Runs',
    'Hike': 'Hikes',
    'Walk': 'Walks',
    'Ride': 'Rides',
    'Workout': 'Workouts',
}


@dataclass
class WeeklyReport:
    title: str
    body: str  # HTML


def build_weekly_report(start_date, end_date, db_path='strava.db'):
    """Return the WeeklyReport for a date range, or None if it has no activities."""
    activities = get_individual_activities(
        start_date=start_date, end_date=end_date, db_path=db_path)
    if not activities:
        return None

    by_type = {}
    for activity in activities:
        by_type.setdefault(activity['type'], []).append(activity)

    lines = []
    for activity_type, group in by_type.items():
        lines.append(f"<h2>{_plural(activity_type)}</h2>")
        lines.append("<ul>")
        lines.extend(_activity_line(activity) for activity in group)
        lines.append("</ul>")
    lines.append(_totals_line(activities))

    return WeeklyReport(
        title=f"Weekly Activities: {format_date_range(start_date, end_date)}",
        body="\n".join(lines),
    )


def _singular(activity_type):
    """'WeightTraining' reads as 'Weight Training'."""
    return re.sub(r'(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', activity_type)


def _plural(activity_type):
    return PLURALS.get(activity_type, _singular(activity_type))


def _miles(meters):
    """Distance text, or None when it would read as zero."""
    text = f"{meters / METERS_PER_MILE:.2f}"
    return None if text == '0.00' else f"{text} mi"


def _feet(meters):
    text = f"{meters * METERS_TO_FEET:,.0f}"
    return None if text == '0' else f"{text} ft"


def _duration(seconds):
    if not seconds:
        return None
    hours, minutes = seconds // 3600, (seconds % 3600) // 60
    return f"{hours}h {minutes}m" if hours else f"{minutes}m"


def _join(*parts):
    return ", ".join(part for part in parts if part)


def _activity_line(activity):
    day = date.fromisoformat(activity['local_date']).strftime('%a %m/%d')
    name = escape(activity['name'] or _singular(activity['type']))
    url = f"https://www.strava.com/activities/{activity['activity_id']}"
    details = _join(_miles(activity['distance']), _duration(activity['time']),
                    _feet(activity['elevation']))
    suffix = f" — {details}" if details else ""
    return f'<li><strong>{day}</strong>: <a href="{url}">{name}</a>{suffix}</li>'


def _totals_line(activities):
    counts = Counter(a['type'] for a in activities)
    types = ", ".join(
        f"{n} {_singular(t) if n == 1 else _plural(t)}" for t, n in counts.items())
    amounts = _join(_miles(sum(a['distance'] for a in activities)),
                    _duration(sum(a['time'] for a in activities)))
    prefix = f"{amounts} — " if amounts else ""
    return f"<p><strong>Totals</strong>: {prefix}{types}</p>"
