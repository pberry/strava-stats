"""Tests for the weekly report, from stored activities to finished post."""
import itertools

import pytest

from database import save_activities
from weekly_report import build_weekly_report

METERS_PER_MILE = 1609.34
_ids = itertools.count(1)


def _activity(name='Morning Run', type='Run', day='2026-02-17', miles=5.0,
              seconds=2700, elevation_m=30.48):
    return {
        'id': next(_ids), 'name': name, 'type': type,
        'start_date': f'{day}T14:00:00Z', 'start_date_local': f'{day}T06:00:00Z',
        'distance': miles * METERS_PER_MILE, 'moving_time': seconds,
        'total_elevation_gain': elevation_m,
    }


def _report(*activities):
    save_activities(list(activities), db_path='strava.db')
    return build_weekly_report('2026-02-16', '2026-02-22', db_path='strava.db')


def test_a_week_without_activities_has_no_report():
    assert _report(_activity(day='2026-03-10')) is None


def test_title_names_the_week_and_the_body_does_not_repeat_it():
    report = _report(_activity())

    assert report.title == 'Weekly Activities: Feb 16-22, 2026'
    assert '<h1>' not in report.body


def test_a_line_links_to_strava_and_shows_the_details():
    activity = _activity()

    body = _report(activity).body

    assert (f'<li><strong>Tue 02/17</strong>: <a href="https://www.strava.com/activities/{activity["id"]}">'
            'Morning Run</a> — 5.00 mi, 45m, 100 ft</li>') in body


def test_activity_names_are_escaped():
    body = _report(_activity(name='Hill <repeats> & "more"')).body

    assert 'Hill &lt;repeats&gt; &amp; &quot;more&quot;</a>' in body


def test_zero_distance_and_elevation_are_left_out():
    body = _report(_activity(name='Erg', type='Rowing', miles=0, seconds=1800, elevation_m=0)).body

    assert 'Erg</a> — 30m</li>' in body
    assert '<strong>Totals</strong>: 30m — 1 Rowing</p>' in body


def test_activities_are_grouped_under_their_type():
    body = _report(
        _activity(name='First run', day='2026-02-16'),
        _activity(name='A hike', type='Hike', day='2026-02-17'),
        _activity(name='Second run', day='2026-02-18'),
    ).body

    order = ['<h2>Runs</h2>', 'First run', 'Second run', '<h2>Hikes</h2>', 'A hike']
    assert sorted(order, key=body.index) == order


@pytest.mark.parametrize('type, heading, one, two', [
    ('Run', 'Runs', '1 Run', '2 Runs'),
    ('Workout', 'Workouts', '1 Workout', '2 Workouts'),
    ('Rowing', 'Rowing', '1 Rowing', '2 Rowing'),
    ('WeightTraining', 'Weight Training', '1 Weight Training', '2 Weight Training'),
    ('StairStepper', 'Stair Stepper', '1 Stair Stepper', '2 Stair Stepper'),
])
def test_type_names_read_naturally(type, heading, one, two):
    single = _report(_activity(type=type)).body
    assert f'<h2>{heading}</h2>' in single
    assert f'— {one}</p>' in single

    assert f'— {two}</p>' in _report(_activity(type=type)).body


def test_totals_add_up_the_week():
    body = _report(
        _activity(miles=5, seconds=2700),
        _activity(miles=3, seconds=2700),
        _activity(type='Hike', miles=2, seconds=3600),
    ).body

    assert '<strong>Totals</strong>: 10.00 mi, 2h 30m — 2 Runs, 1 Hike</p>' in body
