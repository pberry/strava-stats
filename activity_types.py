"""How to write a Strava activity type, singular and plural."""
import re

# Types that take an "s"; any other type reads the same in the plural
PLURALS = {
    'Run': 'Runs',
    'Hike': 'Hikes',
    'Walk': 'Walks',
    'Ride': 'Rides',
    'Workout': 'Workouts',
}


def singular(activity_type):
    """'WeightTraining' reads as 'Weight Training'."""
    return re.sub(r'(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', activity_type)


def plural(activity_type):
    return PLURALS.get(activity_type, singular(activity_type))
