"""Application setup and Flet entry.

For the scaffold this renders a placeholder screen so the app runs end to end.
Routing, theme, and views are added in later tasks (see docs/tasks.md).
"""

import flet as ft

from habit_tracker import __version__


def main(page: ft.Page) -> None:
    page.title = "Habit Tracker"
    page.window.width = 1000
    page.window.height = 700
    page.window.min_width = 640
    page.window.min_height = 480

    page.add(
        ft.SafeArea(
            ft.Column(
                [
                    ft.Text("Habit Tracker", size=28, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Scaffold running (v{__version__})", size=14),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            ),
            expand=True,
        )
    )


def run() -> None:
    ft.app(target=main)
