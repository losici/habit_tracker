"""Today/recent-day checklist view."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

import flet as ft

if TYPE_CHECKING:
    from habit_tracker.router import AppController


def build_today_view(controller: "AppController") -> ft.Control:
    snapshot = controller.today.get_day(
        controller.state.profile_id, controller.today_day
    )

    def set_done(habit_id: int, done: bool) -> None:
        controller.today.set_done(
            controller.state.profile_id, habit_id, done, snapshot.day
        )
        controller.refresh()

    rows: list[ft.Control] = []
    for item in snapshot.habits:
        habit_id = item.habit.id
        if habit_id is None:
            continue
        streak = controller.streaks.for_habit(
            controller.state.profile_id, habit_id, as_of=snapshot.day
        )
        checkbox = ft.Checkbox(
            key=f"today-habit-{habit_id}-complete",
            value=item.done,
            disabled=not snapshot.editable,
            tooltip="Mark complete",
            semantics_label=f"Mark {item.habit.name} complete",
            on_change=lambda event, hid=habit_id: set_done(
                hid, bool(event.control.value)
            ),
        )
        rows.append(
            ft.Card(
                content=ft.ListTile(
                    leading=checkbox,
                    title=ft.Text(item.habit.name, weight=ft.FontWeight.W_600),
                    subtitle=ft.Text(
                        f"Current streak: {streak.current} "
                        f"• Best: {streak.longest}"
                    ),
                    trailing=ft.Icon(
                        ft.Icons.LOCAL_FIRE_DEPARTMENT,
                        color=(
                            ft.Colors.ORANGE
                            if streak.current
                            else ft.Colors.OUTLINE
                        ),
                    ),
                )
            )
        )

    if not rows:
        rows.append(
            ft.Container(
                padding=40,
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.CELEBRATION, size=48),
                        ft.Text(
                            "Nothing due today"
                            if snapshot.day == date.today()
                            else "Nothing was due this day",
                            size=20,
                        ),
                        ft.TextButton(
                            "Add a habit",
                            icon=ft.Icons.ADD,
                            on_click=lambda _: controller.go("/habits"),
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            )
        )

    status = (
        f"{snapshot.completed_count} of {snapshot.total_count} completed"
        if snapshot.total_count
        else "No habits scheduled"
    )
    return ft.Column(
        [
            ft.Row(
                [
                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_LEFT,
                        tooltip="Previous day",
                        on_click=lambda _: controller.move_today(-1),
                    ),
                    ft.Column(
                        [
                            ft.Text(
                                snapshot.day.strftime("%A, %B %d"),
                                size=24,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.Text(status, color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                        spacing=2,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.CHEVRON_RIGHT,
                        tooltip="Next day",
                        disabled=snapshot.day >= date.today(),
                        on_click=lambda _: controller.move_today(1),
                    ),
                    ft.TextButton(
                        "Today",
                        on_click=lambda _: _return_to_today(controller),
                    ),
                ]
            ),
            ft.ProgressBar(value=snapshot.completion_ratio),
            ft.Text(
                "This day is read-only."
                if not snapshot.editable
                else "Check off each habit as you complete it.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.ListView(controls=rows, expand=True, spacing=8),
        ],
        expand=True,
    )


def _return_to_today(controller: "AppController") -> None:
    controller.today_day = date.today()
    controller.refresh()
