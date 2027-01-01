"""SQLite database for storing Strava activities."""
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone


# SQL for an activity's date: the calendar date where the athlete was.
# Strava always sends start_date_local; the UTC date is a fallback.
_ACTIVITY_DATE = (
    "substr(COALESCE(json_extract(json_payload, '$.start_date_local'), date), 1, 10)")


@dataclass(frozen=True)
class Activity:
    """A stored activity. Distance and elevation are in meters, time in seconds."""
    id: int
    name: str
    type: str
    activity_date: str  # YYYY-MM-DD, where the athlete was
    distance: float
    moving_time: int
    elevation: float


@contextmanager
def _connect(db_path):
    """Yield a connection to an initialised database, as one transaction."""
    try:
        conn = sqlite3.connect(db_path)
        try:
            with conn:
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
                yield conn
        finally:
            conn.close()
    except sqlite3.Error as e:
        raise RuntimeError(f"Database error at {db_path}: {e}")


def _select_activities(db_path, conditions, params):
    """Return the Activities meeting every condition, in the order they started."""
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    with _connect(db_path) as conn:
        rows = conn.execute(f'''
            SELECT activity_id, json_extract(json_payload, '$.name'), type,
                   {_ACTIVITY_DATE}, distance, time, elevation
            FROM activities {where}
            ORDER BY date
        ''', params)
        return [Activity(*row) for row in rows]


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
    with _connect(db_path) as conn:
        for activity in activities:
            conn.execute('''
                INSERT OR REPLACE INTO activities
                (activity_id, date, type, distance, time, elevation, json_payload)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', _extract_activity_fields(activity))


def get_activities(start_date=None, end_date=None, activity_type=None,
                   db_path='strava.db'):
    """Return Activities, optionally filtered, in the order they started.

    start_date and end_date are inclusive activity dates.
    """
    filters = [
        (f"{_ACTIVITY_DATE} >= ?", start_date),
        (f"{_ACTIVITY_DATE} <= ?", end_date),
        ("type = ?", activity_type),
    ]
    used = [(condition, value) for condition, value in filters if value]
    return _select_activities(db_path, [c for c, _ in used], [v for _, v in used])


def get_activities_started_after(after, db_path='strava.db'):
    """Return Activities that started after a Unix time (all when after is None)."""
    # Stored dates are ISO 8601 UTC strings, so they compare in time order
    since = '' if after is None else (
        datetime.fromtimestamp(after, tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    return _select_activities(db_path, ["date > ?"], [since])


def delete_activities(activity_ids, db_path='strava.db'):
    """Delete activities by activity_id."""
    with _connect(db_path) as conn:
        conn.executemany('DELETE FROM activities WHERE activity_id = ?',
                         [(activity_id,) for activity_id in activity_ids])


def get_last_sync(db_path='strava.db'):
    """Get timestamp of last successful sync."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT value FROM sync_metadata WHERE key = 'last_sync'").fetchone()
    return None if row is None else int(row[0])


def update_last_sync(timestamp, db_path='strava.db'):
    """Update timestamp of last successful sync."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO sync_metadata (key, value) VALUES ('last_sync', ?)",
            (str(timestamp),))
