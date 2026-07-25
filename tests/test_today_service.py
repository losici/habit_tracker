from datetime import date, timedelta

import pytest

from habit_tracker.models import Frequency
from habit_tracker.services.today_service import (
    CheckInNotAllowedError,
    HabitNotFoundError,
    TodayService,
)


TODAY = date(2026, 7, 24)  # Friday


def test_due_today_filters_and_summarizes_completions(
    repos, profile, habit_factory
):
    assert profile.id is not None
    daily = habit_factory(profile.id, "Read", created_on=date(2026, 7, 1))
    friday = habit_factory(
        profile.id,
        "Gym",
        frequency=Frequency.WEEKLY,
        weekdays=frozenset({4}),
        created_on=date(2026, 7, 1),
        sort_order=1,
    )
    habit_factory(
        profile.id,
        "Swim",
        frequency=Frequency.WEEKLY,
        weekdays=frozenset({5}),
        created_on=date(2026, 7, 1),
        sort_order=2,
    )
    habit_factory(
        profile.id,
        "Old",
        created_on=date(2026, 7, 1),
        archived_on=date(2026, 7, 20),
        sort_order=3,
    )
    assert daily.id is not None and friday.id is not None

    service = TodayService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )
    snapshot = service.get_day(profile.id)

    assert [item.habit.id for item in snapshot.habits] == [daily.id, friday.id]
    assert snapshot.completed_count == 0
    assert snapshot.total_count == 2
    assert snapshot.editable is True

    snapshot = service.toggle(profile.id, daily.id)
    assert snapshot.completed_count == 1
    assert snapshot.completion_ratio == 0.5

    snapshot = service.set_done(profile.id, friday.id, True)
    assert snapshot.completed_count == 2


def test_retroactive_window_and_future_days_are_guarded(
    repos, profile, habit_factory
):
    assert profile.id is not None
    habit = habit_factory(profile.id, created_on=date(2026, 7, 1))
    assert habit.id is not None
    service = TodayService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )

    seven_days_ago = TODAY - timedelta(days=7)
    editable = service.set_done(profile.id, habit.id, True, seven_days_ago)
    assert editable.editable is True
    assert editable.completed_count == 1

    eight_days_ago = TODAY - timedelta(days=8)
    assert service.get_day(profile.id, eight_days_ago).editable is False

    with pytest.raises(CheckInNotAllowedError):
        service.toggle(profile.id, habit.id, eight_days_ago)

    with pytest.raises(CheckInNotAllowedError):
        service.toggle(profile.id, habit.id, TODAY + timedelta(days=1))


def test_pre_creation_days_are_not_checkable(
    repos, profile, habit_factory
):
    assert profile.id is not None
    # Habit created "today"; yesterday is before creation and must not appear.
    habit = habit_factory(profile.id, created_on=TODAY)
    assert habit.id is not None
    service = TodayService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )

    yesterday = TODAY - timedelta(days=1)
    snapshot = service.get_day(profile.id, yesterday)
    assert snapshot.habits == ()
    assert snapshot.editable is True

    with pytest.raises(CheckInNotAllowedError):
        service.set_done(profile.id, habit.id, True, yesterday)

    with pytest.raises(CheckInNotAllowedError):
        service.toggle(profile.id, habit.id, yesterday)


def test_cannot_check_in_foreign_or_non_due_habits(
    repos, profile, habit_factory
):
    assert profile.id is not None
    other = repos.profiles.create("marco", "hash", "salt")
    assert other.id is not None
    saturday = habit_factory(
        profile.id,
        "Swim",
        frequency=Frequency.WEEKLY,
        weekdays=frozenset({5}),
        created_on=date(2026, 7, 1),
    )
    foreign = habit_factory(other.id, "Walk", created_on=date(2026, 7, 1))
    assert saturday.id is not None and foreign.id is not None

    service = TodayService(
        repos.habits, repos.completions, today_fn=lambda: TODAY
    )

    with pytest.raises(CheckInNotAllowedError):
        service.toggle(profile.id, saturday.id)

    with pytest.raises(HabitNotFoundError):
        service.toggle(profile.id, foreign.id)
