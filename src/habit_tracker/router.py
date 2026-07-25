"""Application controller, service wiring, and Flet route handling."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta

import flet as ft

from habit_tracker.app_state import AppState
from habit_tracker.data.repositories import (
    CompletionRepo,
    HabitRepo,
    ProfileRepo,
    SettingsRepo,
)
from habit_tracker.models import Profile
from habit_tracker.services.auth_service import AuthService
from habit_tracker.services.habit_service import HabitService
from habit_tracker.services.settings_service import SettingsService
from habit_tracker.services.stats_service import StatsService
from habit_tracker.services.streak_service import StreakService
from habit_tracker.services.today_service import TodayService
from habit_tracker.views.habits_view import build_habits_view
from habit_tracker.views.login_view import build_login_view
from habit_tracker.views.settings_view import build_settings_view
from habit_tracker.views.stats_view import build_stats_view
from habit_tracker.views.today_view import build_today_view

ROUTES = ("/today", "/habits", "/stats")


class AppController:
    def __init__(self, page: ft.Page, conn: sqlite3.Connection) -> None:
        self.page = page
        self.state = AppState(conn=conn)

        self.profile_repo = ProfileRepo(conn)
        self.habit_repo = HabitRepo(conn)
        self.completion_repo = CompletionRepo(conn)
        self.settings_repo = SettingsRepo(conn)

        self.auth = AuthService(self.profile_repo)
        self.habits = HabitService(self.habit_repo)
        self.today = TodayService(self.habit_repo, self.completion_repo)
        self.streaks = StreakService(self.habit_repo, self.completion_repo)
        self.stats = StatsService(self.habit_repo, self.completion_repo)
        self.settings = SettingsService(self.profile_repo, self.settings_repo)

        self.today_day = date.today()
        self.stats_anchor = date.today()

    def start(self, profile: Profile | None = None) -> None:
        self.page.on_route_change = self._on_route_change
        self.page.on_view_pop = self._on_view_pop
        if profile is None:
            self.go("/login")
        else:
            self.complete_login(profile)

    def go(self, route: str) -> None:
        self.page.go(route)

    def refresh(self) -> None:
        self._render(self.page.route)

    def complete_login(self, profile: Profile) -> None:
        self.state.login(profile)
        self.state.week_start = self.settings.get(self.state.profile_id).week_start
        self.today_day = date.today()
        self.stats_anchor = date.today()
        self.go("/today")

    def logout(self) -> None:
        self.state.logout()
        self.go("/login")

    def move_today(self, offset: int) -> None:
        candidate = self.today_day + timedelta(days=offset)
        if candidate <= date.today():
            self.today_day = candidate
            self.refresh()

    def move_stats_week(self, offset: int) -> None:
        candidate = self.stats_anchor + timedelta(days=offset * 7)
        if candidate <= date.today():
            self.stats_anchor = candidate
            self.refresh()

    def shell(
        self, title: str, content: ft.Control, selected_index: int | None
    ) -> ft.View:
        def on_nav(event: ft.ControlEvent) -> None:
            index = int(event.control.selected_index)
            self.go(ROUTES[index])

        profile_name = (
            self.state.current_profile.username
            if self.state.current_profile
            else ""
        )
        rail = ft.NavigationRail(
            selected_index=selected_index,
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=88,
            destinations=[
                ft.NavigationRailDestination(
                    icon=ft.Icons.TODAY_OUTLINED,
                    selected_icon=ft.Icons.TODAY,
                    label="Today",
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.CHECKLIST_OUTLINED,
                    selected_icon=ft.Icons.CHECKLIST,
                    label="Habits",
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.BAR_CHART_OUTLINED,
                    selected_icon=ft.Icons.BAR_CHART,
                    label="Stats",
                ),
            ],
            on_change=on_nav,
        )
        return ft.View(
            route=self.page.route,
            appbar=ft.AppBar(
                title=ft.Text(title),
                actions=[
                    ft.Text(profile_name),
                    ft.IconButton(
                        key="app-settings",
                        icon=ft.Icons.SETTINGS,
                        tooltip="Settings",
                        on_click=lambda _: self.go("/settings"),
                    ),
                ],
            ),
            controls=[
                ft.Row(
                    [
                        rail,
                        ft.VerticalDivider(width=1),
                        ft.Container(content=content, padding=24, expand=True),
                    ],
                    expand=True,
                    vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                )
            ],
        )

    def _on_route_change(self, event: ft.RouteChangeEvent) -> None:
        self._render(event.route)

    def _on_view_pop(self, _: ft.ViewPopEvent) -> None:
        self.go("/today")

    def _render(self, route: str) -> None:
        if route != "/login" and not self.state.is_authenticated:
            self.go("/login")
            return

        if route == "/login":
            view = build_login_view(self)
        elif route == "/today":
            view = self.shell("Today", build_today_view(self), 0)
        elif route == "/habits":
            view = self.shell("Habits", build_habits_view(self), 1)
        elif route == "/stats":
            view = self.shell("Weekly Stats", build_stats_view(self), 2)
        elif route == "/settings":
            view = self.shell("Settings", build_settings_view(self), None)
        else:
            self.go("/today" if self.state.is_authenticated else "/login")
            return

        self.page.views.clear()
        self.page.views.append(view)
        self.page.update()
