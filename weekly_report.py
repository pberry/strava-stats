"""Weekly report formatter for Strava activities."""
from collections import Counter
from datetime import date
from activity_calendar import format_date_range

METERS_PER_MILE = 1609.34
METERS_TO_FEET = 3.281

ACTIVITY_PLURALS = {
    'Run': 'Runs',
    'Hike': 'Hikes',
    'Walk': 'Walks',
    'Ride': 'Rides',
}


def format_weekly_report(activities, start_date, end_date):
    """Format a weekly report of individual activities as HTML."""
    title = f"Activities: {format_date_range(start_date, end_date)}"
    lines = [f"<h1>{title}</h1>"]

    if not activities:
        lines.append("<p>No activities this week.</p>")
        return "\n".join(lines)

    for activity_type, type_activities in _group_by_type(activities).items():
        lines.append(f"<h2>{_plural_label(activity_type)}</h2>")
        lines.append("<ul>")
        lines.extend(_format_activity_line(activity) for activity in type_activities)
        lines.append("</ul>")

    lines.append(_format_summary(activities))

    return "\n".join(lines)


def _group_by_type(activities):
    """Group activities by type, preserving original order within and across groups."""
    grouped = {}
    for activity in activities:
        grouped.setdefault(activity['type'], []).append(activity)
    return grouped


def _plural_label(activity_type):
    return ACTIVITY_PLURALS.get(activity_type, activity_type + 's')


def _format_activity_line(activity):
    day_str = date.fromisoformat(activity['local_date']).strftime('%a %m/%d')
    name = activity['name']
    strava_url = f"https://www.strava.com/activities/{activity['activity_id']}"
    distance = activity['distance'] / METERS_PER_MILE
    time_str = _format_duration(activity['time'])
    elevation = activity['elevation'] * METERS_TO_FEET

    return (
        f'<li><strong>{day_str}</strong>: <a href="{strava_url}">{name}</a> — '
        f'{distance:.2f} mi, {time_str}, {elevation:,.0f} ft</li>'
    )


def _format_duration(seconds):
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60

    if hours > 0:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


def _format_summary(activities):
    total_distance = sum(a['distance'] for a in activities) / METERS_PER_MILE
    total_time = sum(a['time'] for a in activities)
    type_counts = Counter(a['type'] for a in activities)

    type_parts = []
    for activity_type, count in type_counts.items():
        label = activity_type if count == 1 else _plural_label(activity_type)
        type_parts.append(f"{count} {label}")

    summary_line = ", ".join(type_parts)
    return f"<p><strong>Totals</strong>: {total_distance:.2f} mi, {_format_duration(total_time)} — {summary_line}</p>"
