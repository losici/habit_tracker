"""Current and longest streak calculations over scheduled days."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Optional

from habit_tracker.data.repositories import CompletionRepo, HabitRepo
from habit_tracker.models import Habit


class StreakError(Exception):
    """The requested streak cannot be calculated."""


@dataclass(frozen=True)
class Streak:
    current: int
    longest: int


class StreakService:
    """Calculate streaks using device-local calendar dates.

    Only scheduled days participate. An incomplete current day does not break
    the current streak until that day has passed.
    """

    def __init__(
        self,
        habits: HabitRepo,
        completions: CompletionRepo,
        today_fn: Callable[[], date] = date.today,
    ) -> None:
        self.habits = habits
        self.completions = completions
        self._today = today_fn

    def for_habit(
        self, profile_id: int, habit_id: int, as_of: Optional[date] = None
    ) -> Streak:
        habit = self.habits.get(habit_id)
        if habit is None or habit.profile_id != profile_id:
            raise StreakError("Habit not found.")

        end = as_of or self._today()
        if end > self._today():
            raise StreakError("Streaks cannot be calculated for a future day.")

        completed = set(self.completions.completed_days(habit_id))
        created = habit.created_at.date() if habit.created_at else end
        # Pre-creation completions count toward streaks without treating other
        # pre-creation days as misses (PRD C3 AC4).
        pre_creation = [
            day
            for day in sorted(completed)
            if day < created and day <= end and habit.is_scheduled_on(day)
        ]
        start = created if created <= end else end
        due_days = pre_creation + (
            self._scheduled_days(habit, start, end) if start <= end else []
        )
        return Streak(
            current=self._current_streak(due_days, completed, end),
            longest=self._longest_streak(due_days, completed),
        )

    @staticmethod
    def _scheduled_days(habit: Habit, start: date, end: date) -> list[date]:
        result: list[date] = []
        cursor = start
        while cursor <= end:
            if habit.is_scheduled_on(cursor):
                result.append(cursor)
            cursor += timedelta(days=1)
        return result

    @staticmethod
    def _current_streak(
        due_days: list[date], completed: set[date], as_of: date
    ) -> int:
        relevant = due_days
        if due_days and due_days[-1] == as_of and as_of not in completed:
            relevant = due_days[:-1]

        count = 0
        for day in reversed(relevant):
            if day not in completed:
                break
            count += 1
        return count

    @staticmethod
    def _longest_streak(due_days: list[date], completed: set[date]) -> int:
        longest = 0
        run = 0
        for day in due_days:
            if day in completed:
                run += 1
                longest = max(longest, run)
            else:
                run = 0
        return longest
