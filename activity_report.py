"""Generic activity miles report generator."""
from database import get_activities


METERS_PER_MILE = 1609.34
MONTHS = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'
]


def _total_miles(activities):
    return round(sum(a.distance for a in activities) / METERS_PER_MILE, 1)


def _calculate_monthly_breakdown(activities):
    """Calculate miles breakdown by month, skipping months with no activities."""
    monthly_breakdown = []
    for month_num, month in enumerate(MONTHS, start=1):
        in_month = [a for a in activities if int(a.activity_date[5:7]) == month_num]
        if in_month:
            monthly_breakdown.append({
                'month': month,
                'miles': _total_miles(in_month),
                'count': len(in_month)
            })

    return monthly_breakdown


def calculate_activity_miles(year, activity_type, db_path='strava.db'):
    """Calculate total miles for any activity type with monthly breakdown."""
    activities = get_activities(
        start_date=f'{year}-01-01',
        end_date=f'{year}-12-31',
        activity_type=activity_type,
        db_path=db_path
    )

    return {
        'total_miles': _total_miles(activities),
        'activity_count': len(activities),
        'monthly_breakdown': _calculate_monthly_breakdown(activities)
    }
