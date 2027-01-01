#!/usr/bin/env python3
"""Sync activities from Strava API to local database."""
import sys
import time
from dataclasses import dataclass, field
import requests
from strava_api import fetch_activities
from credentials import strava_access_token
from database import (
    save_activities, delete_activities, get_activities_started_after,
    get_last_sync, update_last_sync,
)

# Every sync re-reads this far back from the previous one, so late uploads
# and edits are picked up
WINDOW_SECONDS = 15 * 24 * 60 * 60

# More missing activities than this looks like a fault, not deletions
MAX_REMOVALS = 10


@dataclass
class SyncResult:
    """What a sync changed. Activities are dicts with activity_id, date and name."""
    fetched: int = 0
    removed: list = field(default_factory=list)
    held_back: list = field(default_factory=list)  # missing, but too many to remove


def sync_activities(db_path='strava.db', fetch=None, env_file='.env'):
    """Bring the local copy into agreement with Strava.

    fetch(after=...) returns every activity that started after that Unix time
    (all of them when after is None).
    """
    fetch = fetch or _strava(env_file)
    started = int(time.time())
    last_sync = get_last_sync(db_path=db_path)
    after = last_sync - WINDOW_SECONDS if last_sync else None

    activities = fetch(after=after)
    fetched_ids = {a['id'] for a in activities}
    missing = [a for a in get_activities_started_after(after, db_path=db_path)
               if a['activity_id'] not in fetched_ids]

    held_back = []
    if len(missing) > MAX_REMOVALS:
        missing, held_back = [], missing

    save_activities(activities, db_path=db_path)
    delete_activities([a['activity_id'] for a in missing], db_path=db_path)
    update_last_sync(started, db_path=db_path)

    return SyncResult(fetched=len(activities), removed=missing, held_back=held_back)


def _strava(env_file):
    """Return a fetch function backed by the real Strava API."""
    def fetch(after=None):
        try:
            token = strava_access_token(env_file=env_file)
            return fetch_activities(access_token=token, after=after)
        except requests.RequestException as e:
            raise RuntimeError(f"Could not reach Strava: {e}")
    return fetch


def describe(result):
    """Return lines telling the user what a sync removed or held back."""
    def line(activity):
        return f"  {activity['date'][:10]} (UTC) {activity['name']}"

    lines = []
    if result.removed:
        lines.append(f"Removed {len(result.removed)} activities no longer on Strava:")
        lines += [line(a) for a in result.removed]
    if result.held_back:
        lines.append(
            f"Warning: {len(result.held_back)} local activities are missing from Strava. "
            f"That is more than {MAX_REMOVALS}, so none were removed. "
            "If they really are deleted, move strava.db aside and sync again.")
        lines += [line(a) for a in result.held_back]
    return lines


def main():
    """Main entry point for sync command."""
    try:
        result = sync_activities()
    except RuntimeError as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"✗ Unexpected error: {e}", file=sys.stderr)
        return 1

    print(f"✓ Synced {result.fetched} activities")
    for text in describe(result):
        print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
