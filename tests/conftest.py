"""Shared pytest fixtures using an isolated in-memory SQLite database."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from typing import Callable, Optional

import pytest

from habit_tracker.data.db import connect, init_db
from habit_tracker.data.repositories import (
    CompletionRepo,
    HabitRepo,
    ProfileRepo,
    SettingsRepo,
)
from habit_tracker.models import Frequency, Habit, Profile


@dataclass
class Repositories:
    profiles: ProfileRepo
    habits: HabitRepo
    completions: CompletionRepo
    settings: SettingsRepo


@pytest.fixture
def conn() -> sqlite3.Connection:
    connection = connect(":memory:")
    init_db(connection)
    yield connection
    connection.close()


@pytest.fixture
def repos(conn: sqlite3.Connection) -> Repositories:
    return Repositories(
        profiles=ProfileRepo(conn),
        habits=HabitRepo(conn),
        completions=CompletionRepo(conn),
        settings=SettingsRepo(conn),
    )


@pytest.fixture
def profile(repos: Repositories) -> Profile:
    return repos.profiles.create("sara", "test-hash", "test-salt")


@pytest.fixture
def habit_factory(
    conn: sqlite3.Connection, repos: Repositories
) -> Callable[..., Habit]:
    def create_habit(
        profile_id: int,
        name: str = "Read",
        frequency: Frequency = Frequency.DAILY,
        weekdays: frozenset[int] = frozenset(),
        created_on: Optional[date] = None,
        archived_on: Optional[date] = None,
        sort_order: int = 0,
    ) -> Habit:
        habit = repos.habits.create(
            Habit(
                id=None,
                profile_id=profile_id,
                name=name,
                frequency=frequency,
                weekdays=weekdays,
                sort_order=sort_order,
                archived=archived_on is not None,
            )
        )
        assert habit.id is not None
        if created_on or archived_on:
            conn.execute(
                "UPDATE habits SET created_at = COALESCE(?, created_at), "
                "archived = ?, archived_at = ? WHERE id = ?",
                (
                    f"{created_on.isoformat()} 08:00:00" if created_on else None,
                    int(archived_on is not None),
                    (
                        f"{archived_on.isoformat()} 08:00:00"
                        if archived_on
                        else None
                    ),
                    habit.id,
                ),
            )
            conn.commit()
            refreshed = repos.habits.get(habit.id)
            assert refreshed is not None
            habit = refreshed
        return habit

    return create_habit
