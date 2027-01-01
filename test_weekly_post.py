"""Tests for weekly post CLI orchestrator."""
import os
from unittest.mock import patch
import pytest
from sync import SyncResult
from weekly_post import main


def _mock_env():
    return {
        'STRAVA_CLIENT_ID': '12345',
        'STRAVA_CLIENT_SECRET': 'secret',
        'STRAVA_ACCESS_TOKEN': 'token',
        'STRAVA_REFRESH_TOKEN': 'refresh',
        'STRAVA_TOKEN_EXPIRES_AT': '9999999999',
        'WP_URL': 'https://blog.example.com',
        'WP_USERNAME': 'pat',
        'WP_APP_PASSWORD': 'xxxx',
    }


@patch('weekly_post.create_post')
@patch('weekly_post.format_weekly_report')
@patch('weekly_post.get_individual_activities')
@patch('weekly_post.sync_activities')
def test_calls_pipeline_in_order(mock_sync, mock_query, mock_format, mock_post):
    """Calls pipeline steps in correct order."""
    mock_sync.return_value = SyncResult()
    mock_query.return_value = [{'type': 'Run', 'name': 'Test'}]
    mock_format.return_value = '<h1>Report</h1>'
    mock_post.return_value = {'id': 1, 'link': 'https://blog.example.com/?p=1'}

    with patch.dict(os.environ, _mock_env(), clear=False):
        with patch('weekly_post.time.time', return_value=1740700800):
            result = main(post_to_wordpress=True)

    assert result == 0
    mock_sync.assert_called_once()
    mock_query.assert_called_once()
    mock_format.assert_called_once()
    mock_post.assert_called_once()


@patch('weekly_post.get_individual_activities')
@patch('weekly_post.sync_activities')
def test_skips_posting_when_no_activities(mock_sync, mock_query, capsys):
    """Skips posting when no activities found (returns 0)."""
    mock_sync.return_value = SyncResult()
    mock_query.return_value = []

    with patch.dict(os.environ, _mock_env(), clear=False):
        with patch('weekly_post.time.time', return_value=1740700800):
            result = main()

    assert result == 0
    captured = capsys.readouterr()
    assert "No activities" in captured.out


@patch('weekly_post.sync_activities')
def test_returns_1_on_runtime_error(mock_sync, capsys):
    """Returns 1 on RuntimeError."""
    mock_sync.side_effect = RuntimeError("Token refresh failed")

    with patch.dict(os.environ, _mock_env(), clear=False):
        result = main()

    assert result == 1
    captured = capsys.readouterr()
    assert "Token refresh failed" in captured.err


@patch('weekly_post.create_post')
@patch('weekly_post.format_weekly_report')
@patch('weekly_post.get_individual_activities')
@patch('weekly_post.sync_activities')
def test_prints_post_url_on_success(mock_sync, mock_query, mock_format, mock_post, capsys):
    """Prints post URL on success."""
    mock_sync.return_value = SyncResult()
    mock_query.return_value = [{'type': 'Run', 'name': 'Test'}]
    mock_format.return_value = '<h1>Report</h1>'
    mock_post.return_value = {'id': 42, 'link': 'https://blog.example.com/?p=42'}

    with patch.dict(os.environ, _mock_env(), clear=False):
        with patch('weekly_post.time.time', return_value=1740700800):
            with patch('weekly_post._update_last_post_time'):
                main(post_to_wordpress=True)

    captured = capsys.readouterr()
    assert "https://blog.example.com/?p=42" in captured.out


class TestWeekOptions:
    """Tests for --date and --week."""

    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    def test_queries_the_requested_week(self, mock_sync, mock_query):
        mock_sync.return_value = SyncResult()
        mock_query.return_value = []

        main(day='2026-03-26')

        assert mock_query.call_args.kwargs['start_date'] == '2026-03-23'
        assert mock_query.call_args.kwargs['end_date'] == '2026-03-29'

    @patch('weekly_post.sync_activities')
    def test_bad_week_is_reported_without_syncing(self, mock_sync, capsys):
        assert main(week=54) == 1

        assert "Week must be between 1 and 53" in capsys.readouterr().err
        mock_sync.assert_not_called()


class TestDefaultBehavior:
    """Tests for the default (post_to_wordpress=False) print-only behaviour."""

    @patch('weekly_post.create_post')
    @patch('weekly_post.format_weekly_report')
    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    def test_prints_report_without_posting_by_default(
        self, mock_sync, mock_query, mock_format, mock_post, capsys
    ):
        """Default run prints title and HTML report body, does not call create_post."""
        mock_sync.return_value = SyncResult()
        mock_query.return_value = [{'type': 'Run', 'name': 'Morning Run'}]
        mock_format.return_value = '<h1>Weekly report content</h1>'

        with patch.dict(os.environ, _mock_env(), clear=False):
            with patch('weekly_post.time.time', return_value=1740700800):
                result = main()

        assert result == 0
        mock_post.assert_not_called()
        captured = capsys.readouterr()
        assert 'Title:' in captured.out
        assert '<h1>Weekly report content</h1>' in captured.out

    @patch('weekly_post.format_weekly_report')
    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    def test_does_not_update_last_post_time_by_default(
        self, mock_sync, mock_query, mock_format
    ):
        """Default run does not persist last_post_time."""
        mock_sync.return_value = SyncResult()
        mock_query.return_value = [{'type': 'Run', 'name': 'Morning Run'}]
        mock_format.return_value = '<h1>Report</h1>'

        with patch.dict(os.environ, _mock_env(), clear=False):
            with patch('weekly_post.time.time', return_value=1740700800):
                with patch('weekly_post._update_last_post_time') as mock_update:
                    main()

        mock_update.assert_not_called()

    @patch('weekly_post.format_weekly_report')
    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    def test_default_still_syncs_and_formats(
        self, mock_sync, mock_query, mock_format
    ):
        """Default run still syncs activities and formats the report."""
        mock_sync.return_value = SyncResult()
        mock_query.return_value = [{'type': 'Run', 'name': 'Morning Run'}]
        mock_format.return_value = '<h1>Report</h1>'

        with patch.dict(os.environ, _mock_env(), clear=False):
            with patch('weekly_post.time.time', return_value=1740700800):
                main()

        mock_sync.assert_called_once()
        mock_format.assert_called_once()

    @patch('weekly_post.load_wp_credentials')
    @patch('weekly_post.format_weekly_report')
    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    def test_does_not_load_wp_credentials_by_default(
        self, mock_sync, mock_query, mock_format, mock_creds
    ):
        """Default run never touches WordPress credentials."""
        mock_sync.return_value = SyncResult()
        mock_query.return_value = [{'type': 'Run', 'name': 'Morning Run'}]
        mock_format.return_value = '<h1>Report</h1>'

        with patch.dict(os.environ, _mock_env(), clear=False):
            with patch('weekly_post.time.time', return_value=1740700800):
                main()

        mock_creds.assert_not_called()


class TestPostToWordpress:
    """Tests for post_to_wordpress=True (the --post-to-wordpress CLI flag)."""

    @patch('weekly_post.create_post')
    @patch('weekly_post.format_weekly_report')
    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    def test_posts_and_prints_link(
        self, mock_sync, mock_query, mock_format, mock_post, capsys
    ):
        """Posts to WordPress and prints the resulting link, and updates last_post_time."""
        mock_sync.return_value = SyncResult()
        mock_query.return_value = [{'type': 'Run', 'name': 'Morning Run'}]
        mock_format.return_value = '<h1>Weekly report content</h1>'
        mock_post.return_value = {'id': 42, 'link': 'https://blog.example.com/?p=42'}

        with patch.dict(os.environ, _mock_env(), clear=False):
            with patch('weekly_post.time.time', return_value=1740700800):
                with patch('weekly_post._update_last_post_time') as mock_update:
                    result = main(post_to_wordpress=True)

        assert result == 0
        mock_post.assert_called_once()
        mock_update.assert_called_once()
        captured = capsys.readouterr()
        assert "https://blog.example.com/?p=42" in captured.out
