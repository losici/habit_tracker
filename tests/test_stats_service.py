from datetime import date

import pytest

from habit_tracker.models import Frequency
from habit_tracker.services.stats_service import StatsError, StatsService


TODAY = date(2026, 7, 24)  # Friday


def test_weekly_stats_aggregate_completion_and_trend(
    repos, profile, habit_factory
):
    assert profile.id is not None
    daily = habit_factory(
        profile.id, "Read", created_on=date(2026, 7, 13), sort_order=0
    )
    weekly = habit_factory(
        profile.id,
        "Gym",
        frequency=Frequency.WEEKLY,
        weekdays=frozenset({0, 2, 4}),
        created_on=date(2026, 7, 13),
        sort_order=1,
    )
    assert daily.id is not None and weekly.id is not None

    # Previous week: Mon/Wed/Fri for weekly + Mon-Sun for daily (through Sun).
    for day in range(13, 20):
        repos.completions.set_done(daily.id, date(2026, 7, day))
    for day in (13, 15, 17):
        repos.completions.set_done(weekly.id, date(2026, 7, day))

    # Current week through Friday.
    for day in (20, 21, 22, 24):
        repos.completions.set_done(daily.id, date(2026, 7, day))
    for day in (20, 22, 24):
        repos.completions.set_done(weekly.id, date(2026, 7, day))

    service = StatsService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )
    stats = service.weekly(profile.id, week_start_day=0)

    assert stats.week_start == date(2026, 7, 20)
    assert stats.week_end == date(2026, 7, 26)
    assert stats.due_count == 8  # daily Mon-Fri + weekly Mon/Wed/Fri
    assert stats.completed_count == 7
    assert stats.completion_rate == pytest.approx(0.875)
    assert stats.previous_rate == pytest.approx(1.0)
    assert stats.trend == pytest.approx(-0.125)
    assert len(stats.days) == 7
    assert len(stats.habits) == 2


def test_weekly_stats_skip_future_days_and_archived_period(
    repos, profile, habit_factory
):
    assert profile.id is not None
    archived = habit_factory(
        profile.id,
        "Old",
        created_on=date(2026, 7, 20),
        archived_on=date(2026, 7, 22),
    )
    active = habit_factory(
        profile.id, "Read", created_on=date(2026, 7, 20), sort_order=1
    )
    assert archived.id is not None and active.id is not None
    repos.completions.set_done(archived.id, date(2026, 7, 20))
    repos.completions.set_done(archived.id, date(2026, 7, 21))
    repos.completions.set_done(active.id, date(2026, 7, 20))

    service = StatsService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )
    stats = service.weekly(profile.id, week_start_day=0)

    # Archive ends on July 22, so due days for archived habit are Mon-Tue only.
    # Active habit: Mon-Fri. Future Sat/Sun are ignored.
    by_name = {row.habit.name: row for row in stats.habits}
    assert by_name["Old"].due_count == 2
    assert by_name["Old"].completed_count == 2
    assert by_name["Read"].due_count == 5
    assert by_name["Read"].completed_count == 1


def test_weekly_stats_reject_future_week(repos, profile):
    assert profile.id is not None
    service = StatsService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )

    with pytest.raises(StatsError):
        service.weekly(profile.id, anchor=date(2026, 8, 3))


def test_pre_creation_completions_count_in_weekly_stats(
    repos, profile, habit_factory
):
    assert profile.id is not None
    # Created Friday; a Thursday completion still counts in this week's stats.
    habit = habit_factory(profile.id, created_on=TODAY)
    assert habit.id is not None
    repos.completions.set_done(habit.id, date(2026, 7, 23))
    repos.completions.set_done(habit.id, TODAY)

    service = StatsService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )
    stats = service.weekly(profile.id, week_start_day=0)
    row = stats.habits[0]

    assert date(2026, 7, 23) in row.due_days
    assert date(2026, 7, 21) not in row.due_days  # unchecked pre-creation day
    assert row.completed_count == 2
    assert row.due_count == 2  # Thu completion + Fri (created day)