"""Tests for timezone-aware date boundary conversion and queries."""
import os
import tempfile

from database import local_date_to_utc_boundaries, save_activities, get_individual_activities
from query_engine import query_activities


def test_converts_pst_date_to_utc_boundaries():
    """Given a date during PST (UTC-8), returns UTC boundaries offset by 8 hours."""
    utc_start, utc_end = local_date_to_utc_boundaries('2026-02-23', 'America/Los_Angeles')

    assert utc_start == '2026-02-23T08:00:00Z'
    assert utc_end == '2026-02-24T08:00:00Z'


def test_converts_pdt_date_to_utc_boundaries():
    """Given a date during PDT (UTC-7), returns UTC boundaries offset by 7 hours."""
    utc_start, utc_end = local_date_to_utc_boundaries('2026-03-10', 'America/Los_Angeles')

    assert utc_start == '2026-03-10T07:00:00Z'
    assert utc_end == '2026-03-11T07:00:00Z'


def _setup_db(activities):
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    save_activities(activities, db_path=db_path)
    return db_path


def _evening_pacific_activity():
    """Activity at 6 PM Pacific Feb 28 = 2 AM UTC Mar 1."""
    return {
        'id': 100,
        'name': 'Evening Pacific Run',
        'type': 'Run',
        'start_date': '2026-03-01T02:00:00Z',
        'distance': 5000.0,
        'moving_time': 1800,
        'total_elevation_gain': 50.0,
    }


def _late_night_pacific_activity():
    """Activity at 11 PM Pacific Feb 27 = 7 AM UTC Feb 28."""
    return {
        'id': 101,
        'name': 'Late Night Walk',
        'type': 'Walk',
        'start_date': '2026-02-28T07:00:00Z',
        'distance': 3000.0,
        'moving_time': 1200,
        'total_elevation_gain': 10.0,
    }


def test_individual_includes_evening_pacific_activity_on_local_date():
    """Activity at 6 PM Pacific Feb 28 (stored as Mar 1 UTC) is returned for Feb 28 query."""
    db_path = _setup_db([_evening_pacific_activity()])

    try:
        results = get_individual_activities(
            start_date='2026-02-28',
            end_date='2026-02-28',
            db_path=db_path,
        )

        assert len(results) == 1
        assert results[0]['name'] == 'Evening Pacific Run'
    finally:
        os.unlink(db_path)


def test_individual_excludes_previous_day_pacific_activity():
    """Activity at 11 PM Pacific Feb 27 (stored as Feb 28 UTC) is NOT returned for Feb 28 query."""
    db_path = _setup_db([_late_night_pacific_activity()])

    try:
        results = get_individual_activities(
            start_date='2026-02-28',
            end_date='2026-02-28',
            db_path=db_path,
        )

        assert results == []
    finally:
        os.unlink(db_path)


def test_query_activities_includes_evening_pacific_activity_on_local_date():
    """Aggregation query includes activity at 6 PM Pacific Feb 28 when querying Feb 28."""
    db_path = _setup_db([_evening_pacific_activity()])

    try:
        result = query_activities(
            start_date='2026-02-28',
            end_date='2026-02-28',
            db_path=db_path,
        )

        assert result['count'] == 1
        assert result['total_distance'] == 5000.0
    finally:
        os.unlink(db_path)
