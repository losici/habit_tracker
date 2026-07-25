from datetime import date

import pytest

from habit_tracker.models import Frequency
from habit_tracker.services.habit_service import (
    HabitAccessError,
    HabitNotFoundError,
    HabitService,
    HabitValidationError,
)


def test_create_and_edit_normalize_name_and_schedule(repos, profile):
    assert profile.id is not None
    service = HabitService(repos.habits)

    habit = service.create(
        profile.id,
        "  Read  ",
        Frequency.WEEKLY,
        weekdays={0, 2},
        color="",
        icon="",
    )

    assert habit.name == "Read"
    assert habit.weekdays == frozenset({0, 2})
    assert habit.color
    assert habit.icon

    edited = service.edit(
        profile.id,
        habit.id,
        name="Read 20 minutes",
        frequency="daily",
        weekdays={1},
        color="#123456",
        icon="book",
    )

    assert edited.name == "Read 20 minutes"
    assert edited.frequency == Frequency.DAILY
    assert edited.weekdays == frozenset()
    assert edited.is_due_on(date(2026, 7, 21))


def test_archive_restore_delete_and_ownership(repos, profile):
    assert profile.id is not None
    other = repos.profiles.create("marco", "hash", "salt")
    assert other.id is not None
    service = HabitService(repos.habits)

    habit = service.create(profile.id, "Read")
    foreign = service.create(other.id, "Walk")

    archived = service.archive(profile.id, habit.id)
    assert archived.archived is True
    assert archived.archived_at is not None
    assert service.list_active(profile.id) == []

    restored = service.restore(profile.id, habit.id)
    assert restored.archived is False
    assert restored.archived_at is None

    with pytest.raises(HabitAccessError):
        service.get(profile.id, foreign.id)

    service.delete(profile.id, habit.id)
    with pytest.raises(HabitNotFoundError):
        service.get(profile.id, habit.id)


def test_reorder_requires_exact_active_set(repos, profile):
    assert profile.id is not None
    service = HabitService(repos.habits)
    first = service.create(profile.id, "Read")
    second = service.create(profile.id, "Gym")

    ordered = service.reorder(profile.id, [second.id, first.id])
    assert [habit.id for habit in ordered] == [second.id, first.id]

    with pytest.raises(HabitValidationError):
        service.reorder(profile.id, [first.id])

    with pytest.raises(HabitValidationError):
        service.create(profile.id, "Swim", Frequency.WEEKLY, weekdays=[])
