"""Tests for the yearly report command."""
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from database import apply_sync
from report import main


def _store_a_run():
    apply_sync([{
        'id': 1, 'name': 'Morning Run', 'type': 'Run', 'start_date': '2025-01-10T18:00:00Z',
        'distance': 5000.0, 'moving_time': 1800, 'total_elevation_gain': 50.0,
    }])


def test_prints_the_report_for_the_year_given(capsys):
    _store_a_run()

    assert main(['2025']) == 0

    captured = capsys.readouterr()
    assert captured.out.startswith('# 2025 Activity Report')
    assert 'Generating' in captured.err


def test_says_when_there_is_nothing_to_report(capsys):
    assert main(['2025']) == 0

    assert 'No activities found for 2025' in capsys.readouterr().out


def test_rejects_a_year_that_is_not_a_number(capsys):
    assert main(['last']) == 1

    assert 'Invalid year "last"' in capsys.readouterr().out


def test_this_year_is_taken_from_pacific_time(capsys):
    # New Year's Eve in California is already January in UTC
    eve = datetime(2025, 12, 31, 23, 30, tzinfo=ZoneInfo('America/Los_Angeles'))

    with patch('activity_calendar.time.time', return_value=eve.timestamp()):
        assert main([]) == 0

    assert 'No activities found for 2025' in capsys.readouterr().out
