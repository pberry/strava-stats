"""Build the yearly report: a year's hikes, runs and walks as Markdown."""
from database import METERS_PER_MILE, get_activities

# Activity types reported, in order
TYPES = ['Hike', 'Run', 'Walk']

MONTHS = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'
]


def build_yearly_report(year, db_path='strava.db'):
    """Return the Markdown report for a year, or None if there is nothing to report."""
    activities = get_activities(
        start_date=f'{year}-01-01', end_date=f'{year}-12-31', db_path=db_path)

    sections = []
    for activity_type in TYPES:
        of_type = [a for a in activities if a.type == activity_type]
        if of_type:
            sections.append(_section(activity_type, of_type))
    if not sections:
        return None

    return f"# {year} Activity Report\n\n" + "".join(sections)


def _miles(activities):
    return round(sum(a.distance for a in activities) / METERS_PER_MILE, 1)


def _section(activity_type, activities):
    plural = f"{activity_type}s"
    lines = [
        f"## {plural}",
        "",
        f"- **Total Miles:** {_miles(activities)}",
        f"- **Total {plural}:** {len(activities)}",
        "",
        "### Monthly Breakdown",
        "",
    ]
    for number, month in enumerate(MONTHS, start=1):
        in_month = [a for a in activities if int(a.activity_date[5:7]) == number]
        if in_month:
            noun = (activity_type if len(in_month) == 1 else plural).lower()
            lines.append(
                f"- **{month}:** {_miles(in_month)} miles ({len(in_month)} {noun})")
    return "\n".join(lines) + "\n\n"
