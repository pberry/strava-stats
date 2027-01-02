"""Build the yearly report: a year's activities as Markdown, by type."""
from activity_types import plural, singular
from database import METERS_PER_MILE, get_activities

# These types come first; the rest follow alphabetically
LEADING_TYPES = ['Hike', 'Run', 'Walk']

# Types left out of the report, mostly activities recorded by mistake
EXCLUDED_TYPES = {'Workout'}

MONTHS = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'
]


def build_yearly_report(year, db_path='strava.db'):
    """Return the Markdown report for a year, or None if there is nothing to report."""
    activities = get_activities(
        start_date=f'{year}-01-01', end_date=f'{year}-12-31', db_path=db_path)

    by_type = {}
    for activity in activities:
        if activity.type not in EXCLUDED_TYPES:
            by_type.setdefault(activity.type, []).append(activity)
    if not by_type:
        return None

    order = [t for t in LEADING_TYPES if t in by_type]
    order += sorted(by_type.keys() - set(LEADING_TYPES))

    sections = [_section(t, by_type[t]) for t in order]
    return f"# {year} Activity Report\n\n" + "".join(sections)


def _miles(activities):
    """Total miles, which is 0.0 when there is no distance worth reporting."""
    return round(sum(a.distance for a in activities) / METERS_PER_MILE, 1)


def _section(activity_type, activities):
    heading = plural(activity_type)
    lines = [f"## {heading}", ""]
    if _miles(activities):
        lines.append(f"- **Total Miles:** {_miles(activities)}")
    lines += [
        f"- **Total {heading}:** {len(activities)}",
        "",
        "### Monthly Breakdown",
        "",
    ]
    for number, month in enumerate(MONTHS, start=1):
        in_month = [a for a in activities if int(a.activity_date[5:7]) == number]
        if not in_month:
            continue
        name = singular if len(in_month) == 1 else plural
        count = f"{len(in_month)} {name(activity_type).lower()}"
        miles = _miles(in_month)
        detail = f"{miles} miles ({count})" if miles else count
        lines.append(f"- **{month}:** {detail}")
    return "\n".join(lines) + "\n\n"
