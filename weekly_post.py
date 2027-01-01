#!/usr/bin/env python3
"""Weekly post CLI orchestrator."""
import argparse
import os
import sys
import time
import sqlite3
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sync import sync_activities, describe
from database import get_individual_activities, _init_database
from weekly_report import format_weekly_report
from wordpress import create_post, load_wp_credentials


def get_week_boundaries(today):
    """Return (start_date, end_date) strings for the Mon-Sun week containing today."""
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    return (monday.strftime('%Y-%m-%d'), sunday.strftime('%Y-%m-%d'))


def get_week_boundaries_for_start(start_date_str):
    """Return (start_date, end_date) for a Mon-Sun week beginning on start_date_str."""
    from datetime import date
    start = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    end = start + timedelta(days=6)
    return (start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d'))


def get_week_boundaries_for_iso_week(week_number, year=None):
    """Return (start_date, end_date) for ISO week number in the given year."""
    from datetime import date
    if year is None:
        year = date.today().year
    monday = date.fromisocalendar(year, week_number, 1)
    sunday = monday + timedelta(days=6)
    return (monday.strftime('%Y-%m-%d'), sunday.strftime('%Y-%m-%d'))


def _get_last_post_time(db_path='strava.db'):
    """Get timestamp of last successful post from sync_metadata."""
    _init_database(db_path)
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT value FROM sync_metadata WHERE key = 'last_post_time'"
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return int(row[0])
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to get last post time: {e}")


def _update_last_post_time(timestamp, db_path='strava.db'):
    """Update timestamp of last successful post in sync_metadata."""
    _init_database(db_path)
    try:
        with sqlite3.connect(db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO sync_metadata (key, value) VALUES ('last_post_time', ?)",
                (str(timestamp),)
            )
    except sqlite3.Error as e:
        raise RuntimeError(f"Failed to update last post time: {e}")


def main(env_file='.env', db_path='strava.db', post_to_wordpress=False, start_date=None, week=None):
    """Main entry point for weekly post.

    By default, prints the report to stdout without posting anything. Pass
    post_to_wordpress=True to publish it to WordPress instead.

    start_date: 'YYYY-MM-DD' string to use as the Monday of the target week.
    week: ISO week number (int) to use; defaults to the current year.
    """
    try:
        result = sync_activities(db_path=db_path, env_file=env_file)
        # stderr keeps stdout to the report itself
        for text in describe(result):
            print(text, file=sys.stderr)

        if start_date is not None:
            start_date, end_date = get_week_boundaries_for_start(start_date)
        elif week is not None:
            start_date, end_date = get_week_boundaries_for_iso_week(week)
        else:
            today = datetime.fromtimestamp(int(time.time()), tz=ZoneInfo("America/Los_Angeles")).date()
            start_date, end_date = get_week_boundaries(today)

        activities = get_individual_activities(
            start_date=start_date,
            end_date=end_date,
            db_path=db_path,
        )

        if not activities:
            print("No activities found for this period. Skipping post.")
            return 0

        report = format_weekly_report(activities, start_date=start_date, end_date=end_date)

        title = f"Weekly Activities: {_format_title_date_range(start_date, end_date)}"

        if not post_to_wordpress:
            print(f"Title: {title}")
            print(report)
            return 0

        wp_creds = load_wp_credentials(env_file=env_file)

        result = create_post(
            wp_url=wp_creds['wp_url'],
            username=wp_creds['username'],
            app_password=wp_creds['app_password'],
            title=title,
            content=report,
        )

        _update_last_post_time(int(time.time()), db_path=db_path)

        print(f"Posted: {result['link']}")
        return 0

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _format_title_date_range(start_date, end_date):
    """Format date range for post title."""
    start = datetime.strptime(start_date, '%Y-%m-%d')
    end = datetime.strptime(end_date, '%Y-%m-%d')

    if start.month == end.month:
        return f"{start.strftime('%b')} {start.day}-{end.day}, {end.year}"
    return f"{start.strftime('%b')} {start.day} - {end.strftime('%b')} {end.day}, {end.year}"


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Print or post the weekly activity report.')
    parser.add_argument(
        '--post-to-wordpress', action='store_true',
        help='Publish the report to WordPress. Without this flag, the report is printed to stdout.',
    )
    parser.add_argument('--start-date', metavar='YYYY-MM-DD', help='Start date (Monday) of the target week.')
    parser.add_argument('--week', type=int, metavar='N', help='ISO week number of the current year.')
    args = parser.parse_args()
    if args.start_date and args.week:
        parser.error('--start-date and --week are mutually exclusive.')
    sys.exit(main(post_to_wordpress=args.post_to_wordpress, start_date=args.start_date, week=args.week))
