"""Tests for sync, driven through its interface with an in-memory Strava."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest
import requests

from database import get_individual_activities, get_last_sync
from sync import sync_activities


def _epoch(stamp):
    return int(datetime.strptime(stamp, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp())


class FakeStrava:
    """Holds activities and, like Strava, filters `after` on start time."""

    def __init__(self):
        self.activities = {}

    def upload(self, activity_id, start, name='Hike'):
        self.activities[activity_id] = {
            'id': activity_id, 'name': name, 'type': 'Hike', 'start_date': start,
            'distance': 5000.0, 'moving_time': 3600, 'total_elevation_gain': 100.0,
        }

    def fetch(self, after=None):
        return [a for a in self.activities.values()
                if after is None or _epoch(a['start_date']) > after]


@pytest.fixture
def strava():
    return FakeStrava()


@pytest.fixture
def run_sync(strava, monkeypatch):
    """Sync as if the clock read `now`."""
    def run(now):
        monkeypatch.setattr('sync.time.time', lambda: _epoch(now))
        return sync_activities(db_path='strava.db', fetch=strava.fetch)
    return run


def _local_names():
    return [a['name'] for a in get_individual_activities(db_path='strava.db')]


def test_first_sync_stores_everything(strava, run_sync):
    strava.upload(1, '2015-05-01T16:00:00Z', 'Old hike')
    strava.upload(2, '2026-03-01T16:00:00Z', 'New hike')

    run_sync('2026-03-02T00:00:00Z')

    assert _local_names() == ['Old hike', 'New hike']


def test_activity_uploaded_late_is_picked_up(strava, run_sync):
    run_sync('2026-03-08T20:00:00Z')
    strava.upload(1, '2026-03-08T17:00:00Z', 'Started before last sync')

    run_sync('2026-03-09T20:00:00Z')

    assert _local_names() == ['Started before last sync']


def test_edits_are_picked_up(strava, run_sync):
    strava.upload(1, '2026-03-01T16:00:00Z', 'Morning Hike')
    run_sync('2026-03-02T00:00:00Z')
    strava.upload(1, '2026-03-01T16:00:00Z', 'Ridge loop')

    run_sync('2026-03-03T00:00:00Z')

    assert _local_names() == ['Ridge loop']


def test_activity_deleted_on_strava_is_removed_and_reported(strava, run_sync):
    strava.upload(1, '2026-03-01T16:00:00Z', 'Keep')
    strava.upload(2, '2026-03-01T18:00:00Z', 'Delete me')
    run_sync('2026-03-02T00:00:00Z')
    del strava.activities[2]

    result = run_sync('2026-03-03T00:00:00Z')

    assert _local_names() == ['Keep']
    assert [a['name'] for a in result.removed] == ['Delete me']


def test_activities_older_than_the_window_are_never_removed(strava, run_sync):
    strava.upload(1, '2026-01-01T16:00:00Z', 'Old')
    run_sync('2026-03-02T00:00:00Z')
    del strava.activities[1]

    run_sync('2026-03-03T00:00:00Z')

    assert _local_names() == ['Old']


def _sync_then_delete(strava, run_sync, count):
    for i in range(count):
        strava.upload(i, '2026-03-01T16:00:00Z')
    run_sync('2026-03-02T00:00:00Z')
    strava.activities.clear()
    return run_sync('2026-03-03T00:00:00Z')


def test_ten_removals_are_applied(strava, run_sync):
    result = _sync_then_delete(strava, run_sync, 10)

    assert _local_names() == []
    assert len(result.removed) == 10
    assert result.held_back == []


def test_more_than_ten_removals_are_held_back(strava, run_sync):
    result = _sync_then_delete(strava, run_sync, 11)

    assert len(_local_names()) == 11
    assert result.removed == []
    assert len(result.held_back) == 11


def test_failed_fetch_changes_nothing(strava, run_sync):
    strava.upload(1, '2026-03-01T16:00:00Z', 'Keep')
    run_sync('2026-03-02T00:00:00Z')

    def fail(after=None):
        raise RuntimeError('page 2 failed')

    with pytest.raises(RuntimeError):
        sync_activities(db_path='strava.db', fetch=fail)

    assert _local_names() == ['Keep']
    assert get_last_sync(db_path='strava.db') == _epoch('2026-03-02T00:00:00Z')


def test_long_gap_between_syncs_leaves_no_hole(strava, run_sync):
    run_sync('2026-01-01T00:00:00Z')
    strava.upload(1, '2025-12-20T16:00:00Z', 'Just inside the window')
    strava.upload(2, '2026-02-01T16:00:00Z', 'During the gap')

    run_sync('2026-06-01T00:00:00Z')

    assert _local_names() == ['Just inside the window', 'During the gap']


def test_real_strava_uses_a_refreshed_token_and_reports_network_errors():
    with patch('sync.strava_access_token', return_value='fresh') as mock_token:
        with patch('sync.fetch_activities', side_effect=requests.ConnectionError('offline')) as mock_fetch:
            with pytest.raises(RuntimeError, match='offline'):
                sync_activities(db_path='strava.db', env_file='my.env')

    mock_token.assert_called_once_with(env_file='my.env')
    mock_fetch.assert_called_once_with(access_token='fresh', after=None)
