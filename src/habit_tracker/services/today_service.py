"""Daily check-in application logic.

Builds the data needed by the Today screen and applies complete/undo actions.
The service is UI-agnostic; task 9 will render its snapshots with Flet.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Optional

from habit_tracker.data.repositories import CompletionRepo, HabitRepo
from habit_tracker.models import Habit

DEFAULT_RETROACTIVE_DAYS = 7


class TodayError(Exception):
    """Base exception for daily check-in failures."""


class CheckInNotAllowedError(TodayError):
    """The requested day or habit cannot be checked in."""


class HabitNotFoundError(TodayError):
    """The requested habit does not exist for this profile."""


@dataclass(frozen=True)
class DayHabit:
    """One due habit and its completion state for a calendar day."""

    habit: Habit
    done: bool


@dataclass(frozen=True)
class DaySnapshot:
    """All information the Today/recent-day view needs to render."""

    day: date
    habits: tuple[DayHabit, ...]
    completed_count: int
    total_count: int
    editable: bool

    @property
    def completion_ratio(self) -> float:
        """Completed fraction in [0, 1], or 0 for an empty day."""
        return self.completed_count / self.total_count if self.total_count else 0.0


class TodayService:
    """Read due habits and toggle daily completions for one profile."""

    def __init__(
        self,
        habits: HabitRepo,
        completions: CompletionRepo,
        today_fn: Callable[[], date] = date.today,
        retroactive_days: int = DEFAULT_RETROACTIVE_DAYS,
    ) -> None:
        if retroactive_days < 0:
            raise ValueError("retroactive_days cannot be negative")
        self.habits = habits
        self.completions = completions
        self._today = today_fn
        self.retroactive_days = retroactive_days

    def get_day(
        self, profile_id: int, day: Optional[date] = None
    ) -> DaySnapshot:
        """Return due habits and summary for ``day`` (today by default).

        Past days can be viewed even when they are outside the editable window.
        Future days are not available from the daily check-in feature.
        """
        target = day or self._today()
        today = self._today()
        if target > today:
            raise CheckInNotAllowedError("Future days cannot be viewed.")

        due_habits = [
            habit
            for habit in self.habits.list_active(profile_id)
            if self._exists_on(habit, target) and habit.is_due_on(target)
        ]
        completed = self.completions.completions_for_profile(
            profile_id, target, target
        )
        items = tuple(
            DayHabit(
                habit=habit,
                done=target in completed.get(self._require_id(habit), set()),
            )
            for habit in due_habits
        )
        completed_count = sum(item.done for item in items)
        return DaySnapshot(
            day=target,
            habits=items,
            completed_count=completed_count,
            total_count=len(items),
            editable=self.is_editable(target),
        )

    def toggle(
        self, profile_id: int, habit_id: int, day: Optional[date] = None
    ) -> DaySnapshot:
        """Toggle one due habit and return the refreshed day snapshot."""
        target = day or self._today()
        self._require_editable(target)
        habit = self.habits.get(habit_id)
        if habit is None or habit.profile_id != profile_id:
            raise HabitNotFoundError("Habit not found.")
        if habit.archived:
            raise CheckInNotAllowedError("Archived habits cannot be checked in.")
        self._require_not_before_creation(habit, target)
        if not habit.is_due_on(target):
            raise CheckInNotAllowedError("This habit is not due on that day.")

        self.completions.toggle(habit_id, target)
        return self.get_day(profile_id, target)

    def set_done(
        self,
        profile_id: int,
        habit_id: int,
        done: bool,
        day: Optional[date] = None,
    ) -> DaySnapshot:
        """Set an explicit completion state and return the refreshed snapshot."""
        target = day or self._today()
        self._require_editable(target)
        habit = self.habits.get(habit_id)
        if habit is None or habit.profile_id != profile_id:
            raise HabitNotFoundError("Habit not found.")
        if habit.archived:
            raise CheckInNotAllowedError("Archived habits cannot be checked in.")
        self._require_not_before_creation(habit, target)
        if not habit.is_due_on(target):
            raise CheckInNotAllowedError("This habit is not due on that day.")

        self.completions.set_done(habit_id, target, done)
        return self.get_day(profile_id, target)

    def is_editable(self, day: date) -> bool:
        """Whether ``day`` is today or within the configured look-back window."""
        today = self._today()
        earliest = today - timedelta(days=self.retroactive_days)
        return earliest <= day <= today

    def _require_editable(self, day: date) -> None:
        today = self._today()
        if day > today:
            raise CheckInNotAllowedError("Future check-ins are not allowed.")
        if not self.is_editable(day):
            raise CheckInNotAllowedError(
                f"Check-ins can only be edited up to "
                f"{self.retroactive_days} days back."
            )

    @staticmethod
    def _exists_on(habit: Habit, day: date) -> bool:
        """Whether the habit existed on ``day`` (creation date inclusive)."""
        if habit.created_at is None:
            return True
        return habit.created_at.date() <= day

    def _require_not_before_creation(self, habit: Habit, day: date) -> None:
        if not self._exists_on(habit, day):
            raise CheckInNotAllowedError(
                "Habits cannot be checked in before their creation date."
            )

    @staticmethod
    def _require_id(habit: Habit) -> int:
        if habit.id is None:
            raise RuntimeError("A persisted habit is missing its id.")
        return habit.id
