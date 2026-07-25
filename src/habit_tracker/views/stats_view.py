"""Weekly statistics view."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

import flet as ft

if TYPE_CHECKING:
    from habit_tracker.router import AppController


def build_stats_view(controller: "AppController") -> ft.Control:
    stats = controller.stats.weekly(
        controller.state.profile_id,
        anchor=controller.stats_anchor,
        week_start_day=controller.state.week_start,
    )
    rate = stats.completion_rate

    if stats.trend is None:
        trend_text = "No previous-week comparison yet"
        trend_icon = ft.Icons.REMOVE
    elif stats.trend > 0:
        trend_text = f"Up {abs(stats.trend) * 100:.0f} points vs last week"
        trend_icon = ft.Icons.TRENDING_UP
    elif stats.trend < 0:
        trend_text = f"Down {abs(stats.trend) * 100:.0f} points vs last week"
        trend_icon = ft.Icons.TRENDING_DOWN
    else:
        trend_text = "No change vs last week"
        trend_icon = ft.Icons.TRENDING_FLAT

    grid_rows: list[ft.Control] = [
        ft.Row(
            [
                ft.Container(ft.Text("Habit", weight=ft.FontWeight.BOLD), width=180),
                *[
                    ft.Container(
                        ft.Text(day.strftime("%a\n%d"), text_align=ft.TextAlign.CENTER),
                        width=52,
                    )
                    for day in stats.days
                ],
            ]
        )
    ]
    for habit_stats in stats.habits:
        cells: list[ft.Control] = []
        for day in stats.days:
            if day in habit_stats.due_days:
                complete = day in habit_stats.completed_days
                icon = ft.Icons.CHECK_CIRCLE if complete else ft.Icons.CANCEL_OUTLINED
                color = ft.Colors.GREEN if complete else ft.Colors.OUTLINE
            else:
                icon = ft.Icons.REMOVE
                color = ft.Colors.OUTLINE_VARIANT
            cells.append(
                ft.Container(
                    ft.Icon(icon, color=color, size=20),
                    width=52,
                    alignment=ft.alignment.center,
                )
            )
        grid_rows.append(
            ft.Row(
                [
                    ft.Container(
                        ft.Text(habit_stats.habit.name, overflow=ft.TextOverflow.ELLIPSIS),
                        width=180,
                    ),
                    *cells,
                ]
            )
        )

    if not stats.habits:
        grid_rows.append(
            ft.Container(
                ft.Text("No scheduled habits in this week."),
                padding=24,
            )
        )

    per_habit = [
        ft.Column(
            [
                ft.Row(
                    [
                        ft.Text(row.habit.name),
                        ft.Text(
                            f"{row.completed_count}/{row.due_count} "
                            f"({row.completion_rate * 100:.0f}%)"
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.ProgressBar(value=row.completion_rate, color=row.habit.color),
            ],
            spacing=4,
        )
        for row in stats.habits
    ]

    return ft.Column(
        [
            ft.Row(
                [
                    ft.IconButton(
                        ft.Icons.CHEVRON_LEFT,
                        tooltip="Previous week",
                        on_click=lambda _: controller.move_stats_week(-1),
                    ),
                    ft.Text(
                        f"{stats.week_start:%b %d} – {stats.week_end:%b %d, %Y}",
                        size=22,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.IconButton(
                        ft.Icons.CHEVRON_RIGHT,
                        tooltip="Next week",
                        disabled=stats.week_end >= date.today(),
                        on_click=lambda _: controller.move_stats_week(1),
                    ),
                ]
            ),
            ft.ResponsiveRow(
                [
                    ft.Card(
                        content=ft.Container(
                            padding=20,
                            content=ft.Column(
                                [
                                    ft.Text("Overall completion"),
                                    ft.Text(
                                        f"{rate * 100:.0f}%",
                                        size=32,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    ft.Text(
                                        f"{stats.completed_count} of "
                                        f"{stats.due_count} due habits"
                                    ),
                                ],
                                tight=True,
                            ),
                        ),
                        col={"sm": 12, "md": 6},
                    ),
                    ft.Card(
                        content=ft.Container(
                            padding=20,
                            content=ft.Column(
                                [
                                    ft.Text("Weekly trend"),
                                    ft.Icon(trend_icon, size=30),
                                    ft.Text(trend_text),
                                ],
                                tight=True,
                            ),
                        ),
                        col={"sm": 12, "md": 6},
                    ),
                ]
            ),
            ft.Text("Seven-day view", size=18, weight=ft.FontWeight.BOLD),
            ft.Row(
                [ft.Column(grid_rows, spacing=6)],
                scroll=ft.ScrollMode.AUTO,
            ),
            ft.Text("Per habit", size=18, weight=ft.FontWeight.BOLD),
            ft.ListView(per_habit, spacing=12, expand=True),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )
