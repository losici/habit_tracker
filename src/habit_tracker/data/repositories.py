"""Repositories (DAO): the only place that knows SQL.

Each repository wraps a ``sqlite3.Connection`` and returns model objects, never
raw rows. Higher layers (services, views) depend on these methods, not on SQL.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import Optional

from habit_tracker.models import (
    Completion,
    Frequency,
    Habit,
    Profile,
    ProfileSettings,
    mask_to_weekdays,
    weekdays_to_mask,
)


def _parse_created_at(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


class ProfileRepo:
    """Local accounts."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    @staticmethod
    def _row_to_profile(row: sqlite3.Row) -> Profile:
        return Profile(
            id=row["id"],
            username=row["username"],
            password_hash=row["password_hash"],
            password_salt=row["password_salt"],
            created_at=_parse_created_at(row["created_at"]),
        )

    def create(self, username: str, password_hash: str, password_salt: str) -> Profile:
        cur = self.conn.execute(
            "INSERT INTO profiles (username, password_hash, password_salt) "
            "VALUES (?, ?, ?)",
            (username, password_hash, password_salt),
        )
        self.conn.commit()
        created = self.get(cur.lastrowid)
        assert created is not None
        return created

    def get(self, profile_id: int) -> Optional[Profile]:
        row = self.conn.execute(
            "SELECT * FROM profiles WHERE id = ?", (profile_id,)
        ).fetchone()
        return self._row_to_profile(row) if row else None

    def get_by_username(self, username: str) -> Optional[Profile]:
        row = self.conn.execute(
            "SELECT * FROM profiles WHERE username = ?", (username,)
        ).fetchone()
        return self._row_to_profile(row) if row else None

    def list_all(self) -> list[Profile]:
        rows = self.conn.execute(
            "SELECT * FROM profiles ORDER BY username COLLATE NOCASE"
        ).fetchall()
        return [self._row_to_profile(r) for r in rows]

    def count(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]

    def delete(self, profile_id: int) -> None:
        self.conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
        self.conn.commit()


class HabitRepo:
    """Habits belonging to a profile."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    @staticmethod
    def _row_to_habit(row: sqlite3.Row) -> Habit:
        return Habit(
            id=row["id"],
            profile_id=row["profile_id"],
            name=row["name"],
            color=row["color"],
            icon=row["icon"],
            frequency=Frequency(row["frequency"]),
            weekdays=mask_to_weekdays(row["weekdays_mask"]),
            sort_order=row["sort_order"],
            archived=bool(row["archived"]),
            archived_at=_parse_created_at(row["archived_at"]),
            created_at=_parse_created_at(row["created_at"]),
        )

    def create(self, habit: Habit) -> Habit:
        cur = self.conn.execute(
            "INSERT INTO habits "
            "(profile_id, name, color, icon, frequency, weekdays_mask, "
            " sort_order, archived, archived_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                habit.profile_id,
                habit.name,
                habit.color,
                habit.icon,
                habit.frequency.value,
                weekdays_to_mask(habit.weekdays),
                habit.sort_order,
                int(habit.archived),
                habit.archived_at.isoformat() if habit.archived_at else None,
            ),
        )
        self.conn.commit()
        created = self.get(cur.lastrowid)
        assert created is not None
        return created

    def update(self, habit: Habit) -> None:
        if habit.id is None:
            raise ValueError("Cannot update a habit without an id")
        self.conn.execute(
            "UPDATE habits SET name = ?, color = ?, icon = ?, frequency = ?, "
            "weekdays_mask = ?, sort_order = ?, archived = ?, archived_at = ? "
            "WHERE id = ?",
            (
                habit.name,
                habit.color,
                habit.icon,
                habit.frequency.value,
                weekdays_to_mask(habit.weekdays),
                habit.sort_order,
                int(habit.archived),
                habit.archived_at.isoformat() if habit.archived_at else None,
                habit.id,
            ),
        )
        self.conn.commit()

    def get(self, habit_id: int) -> Optional[Habit]:
        row = self.conn.execute(
            "SELECT * FROM habits WHERE id = ?", (habit_id,)
        ).fetchone()
        return self._row_to_habit(row) if row else None

    def list_active(self, profile_id: int) -> list[Habit]:
        rows = self.conn.execute(
            "SELECT * FROM habits WHERE profile_id = ? AND archived = 0 "
            "ORDER BY sort_order, id",
            (profile_id,),
        ).fetchall()
        return [self._row_to_habit(r) for r in rows]

    def list_archived(self, profile_id: int) -> list[Habit]:
        rows = self.conn.execute(
            "SELECT * FROM habits WHERE profile_id = ? AND archived = 1 "
            "ORDER BY sort_order, id",
            (profile_id,),
        ).fetchall()
        return [self._row_to_habit(r) for r in rows]

    def list_all(self, profile_id: int) -> list[Habit]:
        rows = self.conn.execute(
            "SELECT * FROM habits WHERE profile_id = ? ORDER BY sort_order, id",
            (profile_id,),
        ).fetchall()
        return [self._row_to_habit(r) for r in rows]

    def set_archived(self, habit_id: int, archived: bool) -> None:
        self.conn.execute(
            "UPDATE habits SET archived = ? WHERE id = ?",
            (int(archived), habit_id),
        )
        self.conn.commit()

    def delete(self, habit_id: int) -> None:
        self.conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
        self.conn.commit()

    def next_sort_order(self, profile_id: int) -> int:
        row = self.conn.execute(
            "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM habits WHERE profile_id = ?",
            (profile_id,),
        ).fetchone()
        return int(row[0])

    def set_order(self, ordered_habit_ids: list[int]) -> None:
        """Persist a new ordering; index in the list becomes ``sort_order``."""
        self.conn.executemany(
            "UPDATE habits SET sort_order = ? WHERE id = ?",
            [(order, habit_id) for order, habit_id in enumerate(ordered_habit_ids)],
        )
        self.conn.commit()


class SettingsRepo:
    """Per-profile application preferences."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def get(self, profile_id: int) -> ProfileSettings:
        row = self.conn.execute(
            "SELECT profile_id, week_start FROM profile_settings WHERE profile_id = ?",
            (profile_id,),
        ).fetchone()
        if row is None:
            return ProfileSettings(profile_id=profile_id)
        return ProfileSettings(
            profile_id=row["profile_id"], week_start=row["week_start"]
        )

    def set_week_start(self, profile_id: int, week_start: int) -> ProfileSettings:
        self.conn.execute(
            "INSERT INTO profile_settings (profile_id, week_start) VALUES (?, ?) "
            "ON CONFLICT(profile_id) DO UPDATE SET week_start = excluded.week_start",
            (profile_id, week_start),
        )
        self.conn.commit()
        return ProfileSettings(profile_id=profile_id, week_start=week_start)


class CompletionRepo:
    """Daily check-ins for habits."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def set_done(self, habit_id: int, day: date, done: bool = True) -> None:
        if done:
            self.conn.execute(
                "INSERT OR IGNORE INTO completions (habit_id, day) VALUES (?, ?)",
                (habit_id, day.isoformat()),
            )
        else:
            self.conn.execute(
                "DELETE FROM completions WHERE habit_id = ? AND day = ?",
                (habit_id, day.isoformat()),
            )
        self.conn.commit()

    def is_done(self, habit_id: int, day: date) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM completions WHERE habit_id = ? AND day = ?",
            (habit_id, day.isoformat()),
        ).fetchone()
        return row is not None

    def toggle(self, habit_id: int, day: date) -> bool:
        """Flip completion for a habit/day. Returns the new done state."""
        if self.is_done(habit_id, day):
            self.set_done(habit_id, day, False)
            return False
        self.set_done(habit_id, day, True)
        return True

    def completed_days(self, habit_id: int) -> list[date]:
        """All days a habit was completed, ascending (used by the streak engine)."""
        rows = self.conn.execute(
            "SELECT day FROM completions WHERE habit_id = ? ORDER BY day",
            (habit_id,),
        ).fetchall()
        return [date.fromisoformat(r["day"]) for r in rows]

    def completed_days_in_range(
        self, habit_id: int, start: date, end: date
    ) -> set[date]:
        """Completed days for one habit within [start, end] inclusive."""
        rows = self.conn.execute(
            "SELECT day FROM completions "
            "WHERE habit_id = ? AND day >= ? AND day <= ? ORDER BY day",
            (habit_id, start.isoformat(), end.isoformat()),
        ).fetchall()
        return {date.fromisoformat(r["day"]) for r in rows}

    def completions_for_profile(
        self, profile_id: int, start: date, end: date
    ) -> dict[int, set[date]]:
        """Map of habit_id -> completed days in [start, end] for a profile.

        Used by the weekly stats service to aggregate across habits in one query.
        """
        rows = self.conn.execute(
            "SELECT c.habit_id AS habit_id, c.day AS day "
            "FROM completions c JOIN habits h ON h.id = c.habit_id "
            "WHERE h.profile_id = ? AND c.day >= ? AND c.day <= ?",
            (profile_id, start.isoformat(), end.isoformat()),
        ).fetchall()
        result: dict[int, set[date]] = {}
        for r in rows:
            result.setdefault(r["habit_id"], set()).add(date.fromisoformat(r["day"]))
        return result
