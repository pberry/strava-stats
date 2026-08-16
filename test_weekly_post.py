"""Tests for weekly post CLI orchestrator."""
import os
from datetime import date
from unittest.mock import patch, call
import pytest
from weekly_post import main, get_week_boundaries, get_week_boundaries_for_start, get_week_boundaries_for_iso_week


class TestGetWeekBoundaries:
    """Tests for get_week_boundaries pure function."""

    def test_returns_monday_through_sunday_when_today_is_sunday(self):
        assert get_week_boundaries(date(2026, 3, 1)) == ('2026-02-23', '2026-03-01')

    def test_returns_same_day_as_start_when_today_is_monday(self):
        assert get_week_boundaries(date(2026, 2, 23)) == ('2026-02-23', '2026-03-01')

    def test_returns_correct_window_for_mid_week_day(self):
        assert get_week_boundaries(date(2026, 2, 25)) == ('2026-02-23', '2026-03-01')

    def test_handles_month_boundary_crossing(self):
        assert get_week_boundaries(date(2026, 3, 1)) == ('2026-02-23', '2026-03-01')

    def test_handles_year_boundary_crossing(self):
        assert get_week_boundaries(date(2025, 1, 1)) == ('2024-12-30', '2025-01-05')


class TestGetWeekBoundariesForStart:
    """Tests for get_week_boundaries_for_start."""

    def test_returns_7_day_window_from_given_date(self):
        assert get_week_boundaries_for_start('2026-03-23') == ('2026-03-23', '2026-03-29')

    def test_handles_month_boundary(self):
        assert get_week_boundaries_for_start('2026-03-30') == ('2026-03-30', '2026-04-05')

    def test_handles_year_boundary(self):
        assert get_week_boundaries_for_start('2025-12-29') == ('2025-12-29', '2026-01-04')


class TestGetWeekBoundariesForIsoWeek:
    """Tests for get_week_boundaries_for_iso_week."""

    def test_week_13_of_2026(self):
        assert get_week_boundaries_for_iso_week(13, year=2026) == ('2026-03-23', '2026-03-29')

    def test_week_1_of_2026(self):
        assert get_week_boundaries_for_iso_week(1, year=2026) == ('2025-12-29', '2026-01-04')

    def test_week_52_of_2025(self):
        assert get_week_boundaries_for_iso_week(52, year=2025) == ('2025-12-22', '2025-12-28')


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
@patch('weekly_post.get_access_token')
def test_calls_pipeline_in_order(mock_token, mock_sync, mock_query, mock_format, mock_post):
    """Calls pipeline steps in correct order."""
    mock_token.return_value = 'access_token'
    mock_sync.return_value = 5
    mock_query.return_value = [{'type': 'Run', 'name': 'Test'}]
    mock_format.return_value = '<h1>Report</h1>'
    mock_post.return_value = {'id': 1, 'link': 'https://blog.example.com/?p=1'}

    with patch.dict(os.environ, _mock_env(), clear=False):
        with patch('weekly_post.time.time', return_value=1740700800):
            result = main(post_to_wordpress=True)

    assert result == 0
    mock_token.assert_called_once()
    mock_sync.assert_called_once()
    mock_query.assert_called_once()
    mock_format.assert_called_once()
    mock_post.assert_called_once()


@patch('weekly_post.create_post')
@patch('weekly_post.format_weekly_report')
@patch('weekly_post.get_individual_activities')
@patch('weekly_post.sync_activities')
@patch('weekly_post.get_access_token')
def test_uses_pacific_time_not_utc_for_week_boundaries(mock_token, mock_sync, mock_query, mock_format, mock_post):
    """Uses Pacific local date, not UTC, to determine current week."""
    mock_token.return_value = 'access_token'
    mock_sync.return_value = 0
    mock_query.return_value = [{'type': 'Run', 'name': 'Test'}]
    mock_format.return_value = '# Report'
    mock_post.return_value = {'id': 1, 'link': 'https://blog.example.com/?p=1'}

    # 2026-03-02 07:00:00 UTC = 2026-03-01 23:00:00 Pacific (still Sunday)
    # UTC would see Monday Mar 2 → week Mar 2-8 (wrong)
    # Pacific should see Sunday Mar 1 → week Feb 23 - Mar 1 (correct)
    sunday_late_evening_pacific = 1772434800

    with patch.dict(os.environ, _mock_env(), clear=False):
        with patch('weekly_post.time.time', return_value=sunday_late_evening_pacific):
            main()

    query_call = mock_query.call_args
    assert query_call[1]['start_date'] == '2026-02-23'
    assert query_call[1]['end_date'] == '2026-03-01'


@patch('weekly_post.create_post')
@patch('weekly_post.format_weekly_report')
@patch('weekly_post.get_individual_activities')
@patch('weekly_post.sync_activities')
@patch('weekly_post.get_access_token')
def test_uses_week_boundaries_not_last_post_time(mock_token, mock_sync, mock_query, mock_format, mock_post):
    """Uses Monday-Sunday week boundaries regardless of last_post_time."""
    mock_token.return_value = 'access_token'
    mock_sync.return_value = 0
    mock_query.return_value = [{'type': 'Run', 'name': 'Test'}]
    mock_format.return_value = '# Report'
    mock_post.return_value = {'id': 1, 'link': 'https://blog.example.com/?p=1'}

    # 2025-02-28 00:00:00 UTC is a Friday
    # Monday of that week = Feb 24, Sunday = Mar 2
    now = 1740700800

    with patch.dict(os.environ, _mock_env(), clear=False):
        with patch('weekly_post.time.time', return_value=now):
            main()

    query_call = mock_query.call_args
    assert query_call[1]['start_date'] == '2025-02-24'
    assert query_call[1]['end_date'] == '2025-03-02'


@patch('weekly_post.get_individual_activities')
@patch('weekly_post.sync_activities')
@patch('weekly_post.get_access_token')
def test_skips_posting_when_no_activities(mock_token, mock_sync, mock_query, capsys):
    """Skips posting when no activities found (returns 0)."""
    mock_token.return_value = 'access_token'
    mock_sync.return_value = 0
    mock_query.return_value = []

    with patch.dict(os.environ, _mock_env(), clear=False):
        with patch('weekly_post.time.time', return_value=1740700800):
            result = main()

    assert result == 0
    captured = capsys.readouterr()
    assert "No activities" in captured.out


@patch('weekly_post.get_access_token')
def test_returns_1_on_runtime_error(mock_token, capsys):
    """Returns 1 on RuntimeError."""
    mock_token.side_effect = RuntimeError("Token refresh failed")

    with patch.dict(os.environ, _mock_env(), clear=False):
        result = main()

    assert result == 1
    captured = capsys.readouterr()
    assert "Token refresh failed" in captured.err


@patch('weekly_post.create_post')
@patch('weekly_post.format_weekly_report')
@patch('weekly_post.get_individual_activities')
@patch('weekly_post.sync_activities')
@patch('weekly_post.get_access_token')
def test_prints_post_url_on_success(mock_token, mock_sync, mock_query, mock_format, mock_post, capsys):
    """Prints post URL on success."""
    mock_token.return_value = 'access_token'
    mock_sync.return_value = 1
    mock_query.return_value = [{'type': 'Run', 'name': 'Test'}]
    mock_format.return_value = '<h1>Report</h1>'
    mock_post.return_value = {'id': 42, 'link': 'https://blog.example.com/?p=42'}

    with patch.dict(os.environ, _mock_env(), clear=False):
        with patch('weekly_post.time.time', return_value=1740700800):
            with patch('weekly_post._update_last_post_time'):
                main(post_to_wordpress=True)

    captured = capsys.readouterr()
    assert "https://blog.example.com/?p=42" in captured.out


class TestStartDateAndWeekOptions:
    """Tests for --start-date and --week overrides."""

    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    @patch('weekly_post.get_access_token')
    def test_start_date_overrides_current_week(self, mock_token, mock_sync, mock_query):
        mock_token.return_value = 'access_token'
        mock_sync.return_value = 0
        mock_query.return_value = []

        with patch.dict(os.environ, _mock_env(), clear=False):
            main(start_date='2026-03-23')

        query_call = mock_query.call_args
        assert query_call[1]['start_date'] == '2026-03-23'
        assert query_call[1]['end_date'] == '2026-03-29'

    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    @patch('weekly_post.get_access_token')
    def test_week_number_uses_explicit_year(self, mock_token, mock_sync, mock_query):
        mock_token.return_value = 'access_token'
        mock_sync.return_value = 0
        mock_query.return_value = []

        # Pass year explicitly to avoid coupling to current year
        from weekly_post import get_week_boundaries_for_iso_week
        start, end = get_week_boundaries_for_iso_week(13, year=2026)
        assert start == '2026-03-23'
        assert end == '2026-03-29'

    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    @patch('weekly_post.get_access_token')
    def test_start_date_skips_time_based_lookup(self, mock_token, mock_sync, mock_query):
        """When --start-date is given, time.time() should not be called."""
        mock_token.return_value = 'access_token'
        mock_sync.return_value = 0
        mock_query.return_value = []

        with patch.dict(os.environ, _mock_env(), clear=False):
            with patch('weekly_post.time.time') as mock_time:
                main(start_date='2026-03-23')
                mock_time.assert_not_called()


class TestDefaultBehavior:
    """Tests for the default (post_to_wordpress=False) print-only behaviour."""

    @patch('weekly_post.create_post')
    @patch('weekly_post.format_weekly_report')
    @patch('weekly_post.get_individual_activities')
    @patch('weekly_post.sync_activities')
    @patch('weekly_post.get_access_token')
    def test_prints_report_without_posting_by_default(
        self, mock_token, mock_sync, mock_query, mock_format, mock_post, capsys
    ):
        """Default run prints title and HTML report body, does not call create_post."""
        mock_token.return_value = 'access_token'
        mock_sync.return_value = 1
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
    @patch('weekly_post.get_access_token')
    def test_does_not_update_last_post_time_by_default(
        self, mock_token, mock_sync, mock_query, mock_format
    ):
        """Default run does not persist last_post_time."""
        mock_token.return_value = 'access_token'
        mock_sync.return_value = 1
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
    @patch('weekly_post.get_access_token')
    def test_default_still_syncs_and_formats(
        self, mock_token, mock_sync, mock_query, mock_format
    ):
        """Default run still syncs activities and formats the report."""
        mock_token.return_value = 'access_token'
        mock_sync.return_value = 2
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
    @patch('weekly_post.get_access_token')
    def test_does_not_load_wp_credentials_by_default(
        self, mock_token, mock_sync, mock_query, mock_format, mock_creds
    ):
        """Default run never touches WordPress credentials."""
        mock_token.return_value = 'access_token'
        mock_sync.return_value = 1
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
    @patch('weekly_post.get_access_token')
    def test_posts_and_prints_link(
        self, mock_token, mock_sync, mock_query, mock_format, mock_post, capsys
    ):
        """Posts to WordPress and prints the resulting link, and updates last_post_time."""
        mock_token.return_value = 'access_token'
        mock_sync.return_value = 1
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
