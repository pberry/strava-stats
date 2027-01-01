"""Activities are filtered by the date where they happened."""
import pytest

from database import save_activities, get_individual_activities
from query_engine import query_activities


def _activity(activity_id, start_utc, start_local, name):
    return {
        'id': activity_id, 'name': name, 'type': 'Run',
        'start_date': start_utc, 'start_date_local': start_local,
        'distance': 5000.0, 'moving_time': 1800, 'total_elevation_gain': 50.0,
    }


@pytest.fixture
def trip():
    save_activities([
        # Monday morning in Copenhagen, still Sunday in California
        _activity(1, '2026-06-22T04:15:00Z', '2026-06-22T06:15:00Z', 'Denmark'),
        # Sunday evening in California, already Monday in UTC
        _activity(2, '2026-06-22T02:00:00Z', '2026-06-21T19:00:00Z', 'Home'),
    ], db_path='strava.db')


@pytest.mark.parametrize('day, name', [('2026-06-22', 'Denmark'), ('2026-06-21', 'Home')])
def test_listing_uses_the_activity_date(trip, day, name):
    results = get_individual_activities(start_date=day, end_date=day, db_path='strava.db')

    assert [(r['name'], r['local_date']) for r in results] == [(name, day)]


def test_totals_use_the_activity_date(trip):
    result = query_activities(start_date='2026-06-22', end_date='2026-06-28', db_path='strava.db')

    assert result['count'] == 1


def test_listing_stays_in_the_order_things_happened(trip):
    results = get_individual_activities(db_path='strava.db')

    assert [r['name'] for r in results] == ['Home', 'Denmark']
