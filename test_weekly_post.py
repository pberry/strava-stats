"""Tests for the weekly post command. Only Strava and WordPress are faked."""
import os
from unittest.mock import patch

import pytest

from database import save_activities
from sync import SyncResult
from weekly_post import main, _get_last_post_time

WP_ENV = {
    'WP_URL': 'https://blog.example.com',
    'WP_USERNAME': 'someone',
    'WP_APP_PASSWORD': 'xxxx',
}


@pytest.fixture(autouse=True)
def stored_activity():
    save_activities([{
        'id': 1, 'name': 'Morning Run', 'type': 'Run',
        'start_date': '2026-03-24T14:00:00Z', 'start_date_local': '2026-03-24T07:00:00Z',
        'distance': 5000.0, 'moving_time': 1800, 'total_elevation_gain': 50.0,
    }], db_path='strava.db')


@pytest.fixture(autouse=True)
def sync():
    with patch('weekly_post.sync_activities', return_value=SyncResult()) as fake:
        yield fake


@pytest.fixture(autouse=True)
def wordpress():
    link = {'id': 42, 'link': 'https://blog.example.com/?p=42'}
    with patch.dict(os.environ, WP_ENV):
        with patch('weekly_post.create_post', return_value=link) as fake:
            yield fake


def test_prints_the_report_without_posting_by_default(wordpress, capsys):
    assert main(day='2026-03-26') == 0

    out = capsys.readouterr().out
    assert out.startswith('Title: Weekly Activities: Mar 23-29, 2026\n<h2>Runs</h2>')
    assert 'Morning Run' in out
    wordpress.assert_not_called()
    assert _get_last_post_time() is None


def test_posts_the_report_and_records_it(wordpress, capsys):
    assert main(post_to_wordpress=True, day='2026-03-26') == 0

    sent = wordpress.call_args.kwargs
    assert sent['title'] == 'Weekly Activities: Mar 23-29, 2026'
    assert 'Morning Run' in sent['content']
    assert 'Posted: https://blog.example.com/?p=42' in capsys.readouterr().out
    assert _get_last_post_time() is not None


def test_posts_nothing_for_an_empty_week(wordpress, capsys):
    assert main(post_to_wordpress=True, day='2026-01-07') == 0

    assert 'No activities found for Jan 5-11, 2026' in capsys.readouterr().out
    wordpress.assert_not_called()


def test_sync_removals_go_to_stderr(sync, capsys):
    sync.return_value = SyncResult(removed=[{'date': '2026-03-20T00:00:00Z', 'name': 'Gone'}])

    main(day='2026-03-26')

    captured = capsys.readouterr()
    assert 'Gone' in captured.err
    assert 'Gone' not in captured.out


def test_sync_failure_stops_the_post(sync, wordpress, capsys):
    sync.side_effect = RuntimeError('Token refresh failed')

    assert main(post_to_wordpress=True, day='2026-03-26') == 1

    assert 'Token refresh failed' in capsys.readouterr().err
    wordpress.assert_not_called()


def test_bad_week_is_reported_without_syncing(sync, capsys):
    assert main(week=54) == 1

    assert 'Week must be between 1 and 53' in capsys.readouterr().err
    sync.assert_not_called()
