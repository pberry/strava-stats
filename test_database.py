"""Tests for the local database, through its interface."""
import pytest

from database import (
    Activity, apply_sync, get_activities, get_activities_started_after, get_last_sync,
)


def _activity(activity_id, start_utc, start_local=None, name='Outing', activity_type='Run'):
    activity = {
        'id': activity_id, 'name': name, 'type': activity_type, 'start_date': start_utc,
        'distance': 5000.0, 'moving_time': 1800, 'total_elevation_gain': 50.0,
    }
    if start_local:
        activity['start_date_local'] = start_local
    return activity


def _names(activities):
    return [a.name for a in activities]


@pytest.fixture
def trip():
    apply_sync([
        # Monday morning in Copenhagen, still Sunday in California
        _activity(1, '2026-06-22T04:15:00Z', '2026-06-22T06:15:00Z', 'Denmark'),
        # Sunday evening in California, already Monday in UTC
        _activity(2, '2026-06-22T02:00:00Z', '2026-06-21T19:00:00Z', 'Home', 'Hike'),
    ])


def test_returns_activities_in_the_order_they_happened(trip):
    assert get_activities() == [
        Activity(2, 'Home', 'Hike', '2026-06-21', 5000.0, 1800, 50.0),
        Activity(1, 'Denmark', 'Run', '2026-06-22', 5000.0, 1800, 50.0),
    ]


@pytest.mark.parametrize('day, name', [('2026-06-22', 'Denmark'), ('2026-06-21', 'Home')])
def test_filters_by_activity_date_inclusively(trip, day, name):
    assert _names(get_activities(start_date=day, end_date=day)) == [name]


def test_filters_by_type(trip):
    assert _names(get_activities(activity_type='Hike')) == ['Home']


def test_activity_date_falls_back_to_the_utc_date():
    apply_sync([_activity(1, '2026-02-17T18:30:00Z')])

    assert get_activities()[0].activity_date == '2026-02-17'


def test_applying_again_replaces_the_activity():
    apply_sync([_activity(1, '2026-02-17T18:30:00Z', name='Before')])
    apply_sync([_activity(1, '2026-02-17T18:30:00Z', name='After')])

    assert _names(get_activities()) == ['After']


def test_started_after_compares_start_time(trip):
    # 2026-06-22T03:00:00Z, between the two starts
    assert _names(get_activities_started_after(1782097200)) == ['Denmark']
    assert _names(get_activities_started_after(None)) == ['Home', 'Denmark']


def test_applies_saves_removals_and_sync_time_together(trip):
    apply_sync([_activity(3, '2026-06-23T10:00:00Z', name='New')],
               removed_ids=[2], synced_at=1782200000)

    assert _names(get_activities()) == ['Denmark', 'New']
    assert get_last_sync() == 1782200000


@pytest.mark.parametrize('activities, removed_ids', [
    # the second activity is missing its fields
    ([_activity(3, '2026-06-23T10:00:00Z'), {'id': 4}], [2]),
    # the saves succeed, then a removal fails
    ([_activity(3, '2026-06-23T10:00:00Z')], [2, object()]),
])
def test_a_failed_apply_changes_nothing(trip, activities, removed_ids):
    with pytest.raises(RuntimeError):
        apply_sync(activities, removed_ids=removed_ids, synced_at=1782200000)

    assert _names(get_activities()) == ['Home', 'Denmark']
    assert get_last_sync() is None
