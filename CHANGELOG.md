# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- The yearly report includes every activity type, not only hikes, runs and walks, except "Workout" ([#16](https://github.com/pberry/strava-stats/issues/16))

### Fixed
- `report.py` with no year uses Pacific time for "this year", as the weekly report does for "today"
- The yearly report says "1 hike", keeps totals and months on separate lines as bullet lists, and no longer includes the "Generating" status line ([#14](https://github.com/pberry/strava-stats/issues/14))
- A sync that fails while saving leaves the local database as it was, and database connections are closed after use ([#11](https://github.com/pberry/strava-stats/issues/11))

### Removed
- The `last_post_time` record, which was written after posting but never read. Posting the same week twice still publishes two posts ([#12](https://github.com/pberry/strava-stats/issues/12))

### Changed
- Logins are read from `.env` only, not from shell variables ([#9](https://github.com/pberry/strava-stats/issues/9))
- Saving tokens replaces `.env` in one step and makes it readable only by you
- The weekly report body no longer repeats the post title as a heading ([#7](https://github.com/pberry/strava-stats/issues/7))
- Zero distance and elevation are left out of the report
- Type names read naturally, such as "Weight Training" instead of "WeightTrainings"
- Activities count on the date where you did them, not the Pacific date ([#5](https://github.com/pberry/strava-stats/issues/5))
- A plain `weekly_post.py` run on Monday or Tuesday reports the previous week
- `--week N` means the most recent ISO week N that has started
- `--date` replaces `--start-date` and reports the week containing that day
- Sync lists removed and held-back activities by the date where you did them, not the UTC date ([#11](https://github.com/pberry/strava-stats/issues/11))

### Fixed
- `authorize.py` saves the token expiry and no longer needs empty token lines in `.env`
- Appending to a `.env` with no final newline no longer corrupts the last value
- Network failures and rejected tokens give a short error
- Activity names are HTML-escaped in the weekly report
- A bad week number or date gives a short error instead of a traceback
- Date ranges spanning two years show both

### Changed
- Sync now re-reads a 15-day window, picking up late uploads and edits, and removing activities deleted on Strava (at most 10 per run) ([#2](https://github.com/pberry/strava-stats/issues/2))
- `sync.py` refreshes the access token automatically
- Activities are fetched 200 per page, with a request timeout
- Tests can no longer reach the real database, `.env` or network
- `weekly_post.py` now prints the report to stdout by default; posting to WordPress requires the new `--post-to-wordpress` flag (previously posting was the default, gated by an opt-in `--dry-run`)
- Weekly report output is now HTML (generated directly by `weekly_report.py`), grouped under an `<h2>` heading per activity type, instead of a flat markdown list
- `wordpress.create_post()` now sends `content` straight through instead of converting markdown to HTML; the now-unused `_markdown_to_html()` helper was removed

### Fixed
- Date filters now use local (`America/Los_Angeles`) day boundaries instead of UTC, so evening activities land in the correct day and week

### Removed
- `refresh.py` and `refresh_tokens.py`; tokens refresh automatically
- `STRAVA_SYNC_LOOKBACK_SECONDS`, which had no effect when set in `.env`

## [0.3.0] - 2026-02-28

### Added
- Automated weekly blog posting to WordPress via REST API
- Token manager with smart auto-refresh (only refreshes when expired)
- `STRAVA_TOKEN_EXPIRES_AT` tracking in .env for intelligent token refresh
- Individual activity query with date range and type filters
- Weekly report formatter with activity details (name, distance, time, elevation)
- WordPress client with HTTP Basic Auth (Application Passwords)
- Simple markdown-to-HTML converter for WordPress posting
- CLI orchestrator (`weekly_post.py`) — single entry point for cron automation
- `last_post_time` tracking in sync_metadata for incremental posting
- 27 new tests (total: 56)

### Changed
- `update_env_tokens()` now accepts optional `expires_at` parameter
- Token refresh is now automatic — no need to manually run `refresh.py`

### New Environment Variables
- `WP_URL` — WordPress site URL
- `WP_USERNAME` — WordPress username
- `WP_APP_PASSWORD` — WordPress Application Password
- `STRAVA_TOKEN_EXPIRES_AT` — managed automatically by token manager

### New Files
- `token_manager.py` — Smart token refresh (replaces manual `refresh.py` workflow)
- `weekly_report.py` — Weekly activity report formatter
- `wordpress.py` — WordPress REST API client
- `weekly_post.py` — Cron-ready CLI orchestrator

## [0.2.0] - 2026-01-01

### Added
- Comprehensive README.md with setup and usage instructions
- MIT LICENSE file
- CONTRIBUTING.md with contribution guidelines
- Detailed OAuth authorization flow documentation
- Token refresh documentation and usage instructions
- Strava API authentication with OAuth token refresh
- Automatic token refresh and .env file updates
- Activity fetching from Strava API with pagination support
- SQLite database for storing activities with extracted fields and full JSON
- Incremental sync with last sync timestamp tracking
- Query engine for filtering and aggregating activities
- Activity miles reports with meter-to-mile conversion and monthly breakdown (Hikes, Runs, Walks)
- Combined activity report showing all activity types in single document
- Markdown formatter for WordPress-ready report output
- CLI scripts: `authorize.py` for OAuth setup, `refresh.py` for token refresh, `sync.py` for activity sync, `report.py` for combined reports
- Comprehensive error handling with fail-fast principle
- Full test suite with pytest (21 tests)
- Python virtual environment setup
- Git repository initialization

### Changed
- Updated .gitignore to include .pytest_cache/, *.log, and .claude/

### Technical Details
- `auth.py`: OAuth token refresh, authorization code exchange, and .env file management
- `authorize.py`: Interactive CLI script for OAuth authorization with activity:read scope
- `strava_api.py`: Activity fetching with automatic pagination
- `database.py`: SQLite storage with extracted fields + complete JSON payload
  - Metadata table for tracking last sync timestamp
  - Upsert by activity_id prevents duplicates
- `sync.py`: Incremental sync - fetches only new activities since last sync
- `query_engine.py`: Filter by type, date range; aggregate distance, time, elevation
- `activity_report.py`: Generic activity miles calculator for any activity type
  - Month-by-month aggregation with proper date boundaries
  - Leap year handling for February
- `hiking_report.py`: Convenience wrapper around activity_report for hiking
- `combined_report.py`: Format multiple activity types in single markdown report
- `report.py`: CLI script to generate combined Hike/Run/Walk reports
- `markdown_formatter.py`: Format hiking reports as Markdown
  - Title, total miles, total hikes
  - Monthly breakdown section (optional)
  - WordPress-compatible output
- `refresh_tokens.py`: Integration for refresh and save workflow
- All functions include fail-fast error handling
- Context managers for safe resource handling
- Complete test coverage for all functionality

## [0.1.0] - Unreleased

Initial project setup and authentication foundation.
