"""Query engine for filtering and aggregating activities."""
import sqlite3
from database import _init_database, local_date_to_utc_boundaries


def query_activities(activity_type=None, start_date=None, end_date=None,
                     timezone='America/Los_Angeles', db_path='strava.db'):
    """Query activities with filters and return aggregated metrics.

    Date boundaries are interpreted in the given timezone and converted to UTC
    for comparison against stored UTC timestamps.
    """
    _init_database(db_path)

    query = "SELECT COUNT(*), SUM(distance), SUM(time), SUM(elevation) FROM activities WHERE 1=1"
    params = []

    if activity_type:
        query += " AND type = ?"
        params.append(activity_type)

    if start_date:
        utc_start, _ = local_date_to_utc_boundaries(start_date, timezone)
        query += " AND date >= ?"
        params.append(utc_start)

    if end_date:
        _, utc_end = local_date_to_utc_boundaries(end_date, timezone)
        query += " AND date < ?"
        params.append(utc_end)

    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            row = cursor.fetchone()

            count, total_distance, total_time, total_elevation = row

            return {
                'count': count or 0,
                'total_distance': total_distance or 0.0,
                'total_time': total_time or 0,
                'total_elevation': total_elevation or 0.0
            }
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to query activities: {e}")
