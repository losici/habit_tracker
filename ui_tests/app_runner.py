"""Launch the Flet app as a headless web server for Playwright."""

from __future__ import annotations

import os
from datetime import date, timedelta

import flet as ft

from habit_tracker.data.db import connect, init_db
from habit_tracker.router import AppController


def _create_profile(controller: AppController):
    outcome = controller.auth.register(
        "playwright-user", "playwright-password", "playwright-password"
    )
    if not outcome.success or outcome.profile is None:
        raise RuntimeError(outcome.error or "Unable to create Playwright profile")
    return outcome.profile


def _seed_populated_profile(controller: AppController, profile_id: int) -> None:
    habits = [
        controller.habits.create(
            profile_id,
            "Read 10 pages",
            color="#4F46E5",
            icon="menu_book",
        ),
        controller.habits.create(
            profile_id,
            "Drink water",
            color="#0891B2",
            icon="water_drop",
        ),
        controller.habits.create(
            profile_id,
            "Weekend walk",
            frequency="weekly",
            weekdays={5, 6},
            color="#16A34A",
            icon="directions_walk",
        ),
    ]
    archived = controller.habits.create(
        profile_id,
        "Morning meditation",
        color="#9333EA",
        icon="self_improvement",
    )
    if archived.id is None:
        raise RuntimeError("Seeded habit has no id")
    controller.habits.archive(profile_id, archived.id)

    today = date.today()
    for offset in range(14):
        day = today - timedelta(days=offset)
        for index, habit in enumerate(habits):
            if habit.id is None or not habit.is_due_on(day):
                continue
            if (offset + index) % 3 != 0:
                controller.completion_repo.set_done(habit.id, day)


def main(page: ft.Page) -> None:
    """Start the production UI in a deterministic UI-test scenario."""
    page.title = "Habit Tracker UI Tests"
    page.window.width = 1000
    page.window.height = 700
    page.padding = 0
    page.theme_mode = ft.ThemeMode.LIGHT

    conn = connect()
    init_db(conn)
    controller = AppController(page, conn)
    scenario = os.environ.get(
        "HABIT_TRACKER_UI_SCENARIO", "authenticated-empty"
    )

    if scenario == "register":
        controller.start()
        return

    profile = _create_profile(controller)
    if scenario == "login":
        controller.start()
        return
    if scenario == "populated":
        if profile.id is None:
            raise RuntimeError("Playwright profile has no id")
        _seed_populated_profile(controller, profile.id)
    elif scenario != "authenticated-empty":
        raise RuntimeError(f"Unknown UI test scenario: {scenario}")
    controller.start(profile)


if __name__ == "__main__":
    ft.app(
        target=main,
        host="127.0.0.1",
        port=int(os.environ["FLET_SERVER_PORT"]),
        view=None,
    )
