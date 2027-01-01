"""SQLite database for storing Strava activities."""
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def local_date_to_utc_boundaries(date_str, tz_name):
    """Convert a local date string to UTC start/end boundaries.

    Returns (utc_start, utc_end) as ISO 8601 strings where utc_start is
    midnight local time converted to UTC, and utc_end is the next midnight.
    """
    tz = ZoneInfo(tz_name)
    local_start = datetime.strptime(date_str, '%Y-%m-%d').replace(tzinfo=tz)
    local_end = local_start + timedelta(days=1)
    utc_start = local_start.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    utc_end = local_end.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    return (utc_start, utc_end)


def _init_database(db_path):
    """Create database and schema if they don't exist."""
    try:
        with sqlite3.connect(db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS activities (
                    activity_id INTEGER PRIMARY KEY,
                    date TEXT,
                    type TEXT,
                    distance REAL,
                    time INTEGER,
                    elevation REAL,
                    json_payload TEXT
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS sync_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to initialize database at {db_path}: {e}")


def _extract_activity_fields(activity):
    """Extract required fields from activity dict."""
    required = ['id', 'start_date', 'type', 'distance', 'moving_time', 'total_elevation_gain']
    for field in required:
        if field not in activity:
            raise RuntimeError(
                f"Activity missing required field '{field}'. "
                f"Available fields: {list(activity.keys())}"
            )

    return (
        activity['id'],
        activity['start_date'],
        activity['type'],
        activity['distance'],
        activity['moving_time'],
        activity['total_elevation_gain'],
        json.dumps(activity)
    )


def save_activities(activities, db_path='strava.db'):
    """Save activities to database (upsert by activity_id)."""
    _init_database(db_path)

    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            for activity in activities:
                fields = _extract_activity_fields(activity)
                cursor.execute('''
                    INSERT OR REPLACE INTO activities
                    (activity_id, date, type, distance, time, elevation, json_payload)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', fields)
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to save activities to database: {e}")


def get_activities_started_after(after, db_path='strava.db'):
    """Return activities that started after a Unix time (all when after is None)."""
    _init_database(db_path)
    # Stored dates are ISO 8601 UTC strings, so they compare in time order
    since = '' if after is None else (
        datetime.fromtimestamp(after, tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))

    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT activity_id, date, json_extract(json_payload, '$.name') AS name "
                "FROM activities WHERE date > ? ORDER BY date", (since,))
            return [dict(row) for row in rows]
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to query activities from database: {e}")


def delete_activities(activity_ids, db_path='strava.db'):
    """Delete activities by activity_id."""
    _init_database(db_path)

    try:
        with sqlite3.connect(db_path) as conn:
            conn.executemany('DELETE FROM activities WHERE activity_id = ?',
                             [(activity_id,) for activity_id in activity_ids])
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to delete activities from database: {e}")


def get_activities(db_path='strava.db', **filters):
    """Query activities from database."""
    _init_database(db_path)

    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute('SELECT * FROM activities')
            rows = cursor.fetchall()

            return [dict(row) for row in rows]
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to query activities from database: {e}")


def get_individual_activities(start_date=None, end_date=None, activity_type=None,
                              timezone='America/Los_Angeles', db_path='strava.db'):
    """Query individual activities with optional filters.

    Date boundaries are interpreted in the given timezone and converted to UTC
    for comparison against stored UTC timestamps.
    """
    _init_database(db_path)

    try:
        with sqlite3.connect(db_path) as conn:
            query = '''
                SELECT activity_id, date, type, distance, time, elevation,
                       json_extract(json_payload, '$.name') as name
                FROM activities
            '''
            conditions = []
            params = []

            if start_date:
                utc_start, _ = local_date_to_utc_boundaries(start_date, timezone)
                conditions.append("date >= ?")
                params.append(utc_start)
            if end_date:
                _, utc_end = local_date_to_utc_boundaries(end_date, timezone)
                conditions.append("date < ?")
                params.append(utc_end)
            if activity_type:
                conditions.append("type = ?")
                params.append(activity_type)

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            query += " ORDER BY date ASC"

            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to query individual activities: {e}")


def get_last_sync(db_path='strava.db'):
    """Get timestamp of last successful sync."""
    _init_database(db_path)

    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT value FROM sync_metadata WHERE key = 'last_sync'"
            )
            row = cursor.fetchone()

            if row is None:
                return None

            return int(row[0])
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to get last sync timestamp: {e}")


def update_last_sync(timestamp, db_path='strava.db'):
    """Update timestamp of last successful sync."""
    _init_database(db_path)

    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO sync_metadata (key, value) VALUES ('last_sync', ?)",
                (str(timestamp),)
            )
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to update last sync timestamp: {e}")
