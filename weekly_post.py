#!/usr/bin/env python3
"""Weekly post CLI orchestrator."""
import argparse
import os
import sys
import time
import sqlite3
from sync import sync_activities, describe
from database import _init_database
from activity_calendar import requested_week, format_date_range
from weekly_report import build_weekly_report
from wordpress import create_post
from credentials import wordpress_login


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


def main(env_file='.env', db_path='strava.db', post_to_wordpress=False, day=None, week=None):
    """Main entry point for weekly post.

    By default, prints the report to stdout without posting anything. Pass
    post_to_wordpress=True to publish it to WordPress instead.

    day and week choose the week to report; see activity_calendar.requested_week.
    """
    try:
        start_date, end_date = requested_week(week=week, day=day)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    try:
        result = sync_activities(db_path=db_path, env_file=env_file)
        # stderr keeps stdout to the report itself
        for text in describe(result):
            print(text, file=sys.stderr)

        report = build_weekly_report(start_date, end_date, db_path=db_path)

        if report is None:
            print(f"No activities found for {format_date_range(start_date, end_date)}. Skipping post.")
            return 0

        if not post_to_wordpress:
            print(f"Title: {report.title}")
            print(report.body)
            return 0

        wp_creds = wordpress_login(env_file=env_file)

        result = create_post(
            wp_url=wp_creds['wp_url'],
            username=wp_creds['username'],
            app_password=wp_creds['app_password'],
            title=report.title,
            content=report.body,
        )

        _update_last_post_time(int(time.time()), db_path=db_path)

        print(f"Posted: {result['link']}")
        return 0

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Print or post the weekly activity report.')
    parser.add_argument(
        '--post-to-wordpress', action='store_true',
        help='Publish the report to WordPress. Without this flag, the report is printed to stdout.',
    )
    chosen = parser.add_mutually_exclusive_group()
    chosen.add_argument('--date', metavar='YYYY-MM-DD', help='Report the week containing this date.')
    chosen.add_argument('--week', type=int, metavar='N',
                        help='Report the most recent ISO week N that has started.')
    args = parser.parse_args()
    sys.exit(main(post_to_wordpress=args.post_to_wordpress, day=args.date, week=args.week))
