"""Weekly completion statistics and previous-week comparison."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Optional

from habit_tracker.data.repositories import CompletionRepo, HabitRepo
from habit_tracker.models import Habit


class StatsError(Exception):
    """The requested weekly statistics cannot be calculated."""


@dataclass(frozen=True)
class HabitWeekStats:
    habit: Habit
    due_days: frozenset[date]
    completed_days: frozenset[date]

    @property
    def due_count(self) -> int:
        return len(self.due_days)

    @property
    def completed_count(self) -> int:
        return len(self.completed_days & self.due_days)

    @property
    def completion_rate(self) -> float:
        return self.completed_count / self.due_count if self.due_count else 0.0


@dataclass(frozen=True)
class WeeklyStats:
    week_start: date
    week_end: date
    days: tuple[date, ...]
    habits: tuple[HabitWeekStats, ...]
    completed_count: int
    due_count: int
    previous_rate: Optional[float]

    @property
    def completion_rate(self) -> float:
        return self.completed_count / self.due_count if self.due_count else 0.0

    @property
    def trend(self) -> Optional[float]:
        """Difference from previous week in percentage points as a fraction."""
        if self.previous_rate is None:
            return None
        return self.completion_rate - self.previous_rate


class StatsService:
    def __init__(
        self,
        habits: HabitRepo,
        completions: CompletionRepo,
        today_fn: Callable[[], date] = date.today,
    ) -> None:
        self.habits = habits
        self.completions = completions
        self._today = today_fn

    def weekly(
        self,
        profile_id: int,
        anchor: Optional[date] = None,
        week_start_day: int = 0,
    ) -> WeeklyStats:
        if not 0 <= week_start_day <= 6:
            raise StatsError("Week start must be an integer from 0 to 6.")

        today = self._today()
        anchor_day = anchor or today
        start = anchor_day - timedelta(
            days=(anchor_day.weekday() - week_start_day) % 7
        )
        if start > today:
            raise StatsError("Future weeks cannot be viewed.")
        end = start + timedelta(days=6)

        habits, completed_count, due_count = self._aggregate(
            profile_id, start, end, today
        )

        previous_start = start - timedelta(days=7)
        _, previous_completed, previous_due = self._aggregate(
            profile_id,
            previous_start,
            previous_start + timedelta(days=6),
            today,
        )
        previous_rate: Optional[float] = None
        if previous_due:
            previous_rate = previous_completed / previous_due
        elif any(
            habit.created_at
            and habit.created_at.date() <= previous_start + timedelta(days=6)
            for habit in self.habits.list_all(profile_id)
        ):
            previous_rate = 0.0

        return WeeklyStats(
            week_start=start,
            week_end=end,
            days=tuple(start + timedelta(days=i) for i in range(7)),
            habits=habits,
            completed_count=completed_count,
            due_count=due_count,
            previous_rate=previous_rate,
        )

    def _aggregate(
        self, profile_id: int, start: date, end: date, today: date
    ) -> tuple[tuple[HabitWeekStats, ...], int, int]:
        effective_end = min(end, today)
        completed_by_habit = self.completions.completions_for_profile(
            profile_id, start, effective_end
        )
        rows: list[HabitWeekStats] = []

        for habit in self.habits.list_all(profile_id):
            created = habit.created_at.date() if habit.created_at else start
            habit_start = max(start, created)
            habit_end = effective_end
            if habit.archived_at:
                habit_end = min(
                    habit_end, habit.archived_at.date() - timedelta(days=1)
                )
            habit_id = self._require_id(habit)
            completed_days = frozenset(completed_by_habit.get(habit_id, set()))

            due_days: set[date] = set()
            if habit_start <= habit_end:
                due_days.update(
                    day
                    for day in self._date_range(habit_start, habit_end)
                    if habit.is_scheduled_on(day)
                )
            # Pre-creation completions in this week count toward stats without
            # inventing misses for other pre-creation days (PRD C3 AC4).
            if created > start:
                pre_end = min(habit_end, created - timedelta(days=1))
                if start <= pre_end:
                    due_days.update(
                        day
                        for day in self._date_range(start, pre_end)
                        if habit.is_scheduled_on(day) and day in completed_days
                    )

            if not due_days:
                continue
            rows.append(
                HabitWeekStats(
                    habit=habit,
                    due_days=frozenset(due_days),
                    completed_days=completed_days,
                )
            )

        return (
            tuple(rows),
            sum(row.completed_count for row in rows),
            sum(row.due_count for row in rows),
        )

    @staticmethod
    def _date_range(start: date, end: date) -> tuple[date, ...]:
        return tuple(
            start + timedelta(days=offset)
            for offset in range((end - start).days + 1)
        )

    @staticmethod
    def _require_id(habit: Habit) -> int:
        if habit.id is None:
            raise RuntimeError("A persisted habit is missing its id.")
        return habit.id
