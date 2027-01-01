"""Tests for the yearly report, from stored Activities to the final text."""
from database import apply_sync
from yearly_report import build_yearly_report

MILE = 1609.34


def _activity(activity_id, day, activity_type, miles):
    return {
        'id': activity_id, 'name': 'Outing', 'type': activity_type,
        'start_date': f'{day}T18:00:00Z', 'start_date_local': f'{day}T11:00:00Z',
        'distance': miles * MILE, 'moving_time': 1800, 'total_elevation_gain': 50.0,
    }


def test_totals_and_months_for_each_type():
    apply_sync([
        _activity(1, '2025-01-10', 'Run', 5),
        _activity(2, '2025-01-20', 'Run', 3),
        _activity(3, '2025-03-02', 'Run', 2),
        _activity(4, '2025-12-31', 'Hike', 10),
        _activity(5, '2025-06-01', 'Rowing', 4),
        _activity(6, '2024-12-31', 'Walk', 1),
    ])

    assert build_yearly_report(2025) == (
        '# 2025 Activity Report\n\n'
        '## Hikes\n\n'
        '- **Total Miles:** 10.0\n'
        '- **Total Hikes:** 1\n'
        '\n### Monthly Breakdown\n\n'
        '- **December:** 10.0 miles (1 hike)\n'
        '\n'
        '## Runs\n\n'
        '- **Total Miles:** 10.0\n'
        '- **Total Runs:** 3\n'
        '\n### Monthly Breakdown\n\n'
        '- **January:** 8.0 miles (2 runs)\n'
        '- **March:** 2.0 miles (1 run)\n'
        '\n'
    )


def test_a_year_with_nothing_to_report():
    apply_sync([_activity(1, '2025-06-01', 'Rowing', 4)])

    assert build_yearly_report(2025) is None
