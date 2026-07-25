"""Habit-management business logic.

This service validates input and enforces profile ownership before delegating
storage to ``HabitRepo``. It is UI-agnostic and contains no Flet imports.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Iterable

from habit_tracker.data.repositories import HabitRepo
from habit_tracker.models import DEFAULT_COLOR, DEFAULT_ICON, Frequency, Habit


class HabitError(Exception):
    """Base exception for habit-management failures."""


class HabitValidationError(HabitError):
    """User-provided habit data is invalid."""


class HabitNotFoundError(HabitError):
    """The requested habit does not exist."""


class HabitAccessError(HabitError):
    """The requested habit belongs to another profile."""


class HabitService:
    """Create, edit, archive, delete, list, and reorder habits."""

    def __init__(self, habits: HabitRepo) -> None:
        self.habits = habits

    def create(
        self,
        profile_id: int,
        name: str,
        frequency: Frequency | str = Frequency.DAILY,
        weekdays: Iterable[int] = (),
        color: str = DEFAULT_COLOR,
        icon: str = DEFAULT_ICON,
    ) -> Habit:
        normalized_name = self._validate_name(name)
        normalized_frequency, normalized_weekdays = self._validate_schedule(
            frequency, weekdays
        )
        return self.habits.create(
            Habit(
                id=None,
                profile_id=profile_id,
                name=normalized_name,
                color=self._default_if_blank(color, DEFAULT_COLOR),
                icon=self._default_if_blank(icon, DEFAULT_ICON),
                frequency=normalized_frequency,
                weekdays=normalized_weekdays,
                sort_order=self.habits.next_sort_order(profile_id),
            )
        )

    def edit(
        self,
        profile_id: int,
        habit_id: int,
        *,
        name: str,
        frequency: Frequency | str,
        weekdays: Iterable[int] = (),
        color: str = DEFAULT_COLOR,
        icon: str = DEFAULT_ICON,
    ) -> Habit:
        existing = self._owned_habit(profile_id, habit_id)
        normalized_frequency, normalized_weekdays = self._validate_schedule(
            frequency, weekdays
        )
        updated = replace(
            existing,
            name=self._validate_name(name),
            color=self._default_if_blank(color, DEFAULT_COLOR),
            icon=self._default_if_blank(icon, DEFAULT_ICON),
            frequency=normalized_frequency,
            weekdays=normalized_weekdays,
        )
        self.habits.update(updated)
        return updated

    def get(self, profile_id: int, habit_id: int) -> Habit:
        return self._owned_habit(profile_id, habit_id)

    def list_active(self, profile_id: int) -> list[Habit]:
        return self.habits.list_active(profile_id)

    def list_archived(self, profile_id: int) -> list[Habit]:
        return self.habits.list_archived(profile_id)

    def archive(self, profile_id: int, habit_id: int) -> Habit:
        habit = self._owned_habit(profile_id, habit_id)
        if habit.archived:
            return habit
        archived = replace(habit, archived=True, archived_at=datetime.now())
        self.habits.update(archived)
        return archived

    def restore(self, profile_id: int, habit_id: int) -> Habit:
        habit = self._owned_habit(profile_id, habit_id)
        if not habit.archived:
            return habit
        restored = replace(
            habit,
            archived=False,
            archived_at=None,
            sort_order=self.habits.next_sort_order(profile_id),
        )
        self.habits.update(restored)
        return restored

    def delete(self, profile_id: int, habit_id: int) -> None:
        self._owned_habit(profile_id, habit_id)
        self.habits.delete(habit_id)

    def reorder(self, profile_id: int, ordered_habit_ids: list[int]) -> list[Habit]:
        """Persist the complete ordering of a profile's active habits.

        Requiring the exact active ID set prevents accidental omission,
        duplication, or cross-profile modification.
        """
        active = self.habits.list_active(profile_id)
        active_ids = {habit.id for habit in active}
        requested_ids = set(ordered_habit_ids)
        if len(requested_ids) != len(ordered_habit_ids):
            raise HabitValidationError("Habit order contains duplicate entries.")
        if requested_ids != active_ids:
            raise HabitValidationError(
                "Habit order must contain every active habit exactly once."
            )
        self.habits.set_order(ordered_habit_ids)
        return self.habits.list_active(profile_id)

    def _owned_habit(self, profile_id: int, habit_id: int) -> Habit:
        habit = self.habits.get(habit_id)
        if habit is None:
            raise HabitNotFoundError("Habit not found.")
        if habit.profile_id != profile_id:
            raise HabitAccessError("Habit does not belong to this profile.")
        return habit

    @staticmethod
    def _validate_name(name: str) -> str:
        normalized = (name or "").strip()
        if not normalized:
            raise HabitValidationError("Habit name is required.")
        return normalized

    @staticmethod
    def _validate_schedule(
        frequency: Frequency | str, weekdays: Iterable[int]
    ) -> tuple[Frequency, frozenset[int]]:
        try:
            normalized_frequency = Frequency(frequency)
        except ValueError as exc:
            raise HabitValidationError("Unsupported habit frequency.") from exc

        normalized_weekdays = frozenset(weekdays)
        if any(
            not isinstance(weekday, int) or not 0 <= weekday <= 6
            for weekday in normalized_weekdays
        ):
            raise HabitValidationError("Weekdays must be integers from 0 to 6.")
        if normalized_frequency == Frequency.WEEKLY and not normalized_weekdays:
            raise HabitValidationError(
                "Select at least one weekday for a weekly habit."
            )
        if normalized_frequency == Frequency.DAILY:
            normalized_weekdays = frozenset()
        return normalized_frequency, normalized_weekdays

    @staticmethod
    def _default_if_blank(value: str, default: str) -> str:
        normalized = (value or "").strip()
        return normalized or default
