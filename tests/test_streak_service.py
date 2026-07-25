from datetime import date

import pytest

from habit_tracker.models import Frequency
from habit_tracker.services.streak_service import StreakError, StreakService


TODAY = date(2026, 7, 24)  # Friday


def test_daily_streak_ignores_incomplete_today_until_day_ends(
    repos, profile, habit_factory
):
    assert profile.id is not None
    habit = habit_factory(profile.id, created_on=date(2026, 7, 20))
    assert habit.id is not None
    for day in (20, 21, 22):
        repos.completions.set_done(habit.id, date(2026, 7, day))

    service = StreakService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )

    before_today = service.for_habit(profile.id, habit.id)
    assert before_today.current == 0
    assert before_today.longest == 3

    repos.completions.set_done(habit.id, TODAY)
    after_today = service.for_habit(profile.id, habit.id)
    assert after_today.current == 1
    assert after_today.longest == 3


def test_weekly_streak_counts_only_scheduled_days(
    repos, profile, habit_factory
):
    assert profile.id is not None
    habit = habit_factory(
        profile.id,
        "Gym",
        frequency=Frequency.WEEKLY,
        weekdays=frozenset({0, 2, 4}),
        created_on=date(2026, 7, 13),
    )
    assert habit.id is not None
    for day in (13, 15, 17, 20, 22):
        repos.completions.set_done(habit.id, date(2026, 7, day))

    service = StreakService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )
    streak = service.for_habit(profile.id, habit.id)

    # Incomplete Friday does not break the streak yet.
    assert streak.current == 5
    assert streak.longest == 5


def test_streak_rejects_foreign_habits_and_future_days(
    repos, profile, habit_factory
):
    assert profile.id is not None
    other = repos.profiles.create("marco", "hash", "salt")
    assert other.id is not None
    habit = habit_factory(profile.id, created_on=date(2026, 7, 1))
    foreign = habit_factory(other.id, created_on=date(2026, 7, 1))
    assert habit.id is not None and foreign.id is not None

    service = StreakService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )

    with pytest.raises(StreakError):
        service.for_habit(profile.id, foreign.id)

    with pytest.raises(StreakError):
        service.for_habit(profile.id, habit.id, as_of=date(2026, 7, 25))


def test_pre_creation_completions_count_without_inventing_misses(
    repos, profile, habit_factory
):
    assert profile.id is not None
    habit = habit_factory(profile.id, created_on=TODAY)
    assert habit.id is not None
    # Complete Wed and Fri before creation; leave Thu unchecked.
    repos.completions.set_done(habit.id, date(2026, 7, 22))
    repos.completions.set_done(habit.id, date(2026, 7, 24))

    service = StreakService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )
    streak = service.for_habit(profile.id, habit.id)

    # Unchecked Thu before creation is not a miss, so Wed+Fri form a streak.
    assert streak.current == 2
    assert streak.longest == 2