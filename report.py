#!/usr/bin/env python3
"""Print the yearly report for hikes, runs and walks."""
import sys

from activity_calendar import current_date
from yearly_report import build_yearly_report


def main(argv=None):
    """Print the report for the year in argv, or for this year."""
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        try:
            year = int(argv[0])
        except ValueError:
            print(f'✗ Error: Invalid year "{argv[0]}"')
            print('Usage: python report.py [year]')
            return 1
    else:
        year = current_date().year

    # stderr keeps stdout to the report itself
    print(f'Generating activity report for {year}...\n', file=sys.stderr)

    try:
        report = build_yearly_report(year)
    except Exception as e:
        print(f'✗ Error: {e}')
        return 1

    print(report if report else f'No activities found for {year}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
