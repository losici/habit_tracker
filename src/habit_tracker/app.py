"""Application setup and Flet entry."""

import flet as ft

from habit_tracker.data.db import connect, init_db
from habit_tracker.router import AppController


def main(page: ft.Page) -> None:
    page.title = "Habit Tracker"
    page.window.width = 1000
    page.window.height = 700
    page.window.min_width = 640
    page.window.min_height = 480
    page.padding = 0
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.theme = ft.Theme(
        color_scheme_seed=ft.Colors.INDIGO,
        visual_density=ft.VisualDensity.COMFORTABLE,
    )

    conn = connect()
    init_db(conn)
    controller = AppController(page, conn)
    controller.start()


def run() -> None:
    ft.app(target=main)
