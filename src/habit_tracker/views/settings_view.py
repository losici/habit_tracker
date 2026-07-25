"""Profile settings and local-data actions."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

import flet as ft

if TYPE_CHECKING:
    from habit_tracker.router import AppController

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def build_settings_view(controller: "AppController") -> ft.Control:
    settings = controller.settings.get(controller.state.profile_id)

    week_start = ft.Dropdown(
        key="settings-week-start",
        label="Week starts on",
        value=str(settings.week_start),
        options=[
            ft.DropdownOption(key=str(index), text=label)
            for index, label in enumerate(WEEKDAYS)
        ],
        width=260,
    )

    def update_week_start(event: ft.ControlEvent) -> None:
        value = int(event.control.value)
        controller.settings.set_week_start(controller.state.profile_id, value)
        controller.state.week_start = value
        controller.stats_anchor = date.today()
        controller.page.open(ft.SnackBar(ft.Text("Week-start preference saved.")))

    week_start.on_change = update_week_start

    return ft.Column(
        [
            ft.Text("Preferences", size=24, weight=ft.FontWeight.BOLD),
            ft.Card(
                content=ft.Container(
                    padding=20,
                    content=ft.Column(
                        [
                            week_start,
                            ft.ListTile(
                                leading=ft.Icon(ft.Icons.HISTORY),
                                title=ft.Text("Retroactive check-ins"),
                                subtitle=ft.Text(
                                    "Completions can be edited up to 7 days back."
                                ),
                            ),
                        ]
                    ),
                )
            ),
            ft.Text("Local data", size=20, weight=ft.FontWeight.BOLD),
            ft.Card(
                content=ft.Container(
                    padding=20,
                    content=ft.Column(
                        [
                            ft.Text("Database location"),
                            ft.Text(
                                str(controller.settings.data_location()),
                                selectable=True,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                            ft.Text(
                                "All profiles and habit history are stored locally "
                                "in this SQLite file."
                            ),
                        ]
                    ),
                )
            ),
            ft.Row(
                [
                    ft.OutlinedButton(
                        "Log out",
                        key="settings-logout",
                        icon=ft.Icons.LOGOUT,
                        on_click=lambda _: controller.logout(),
                    ),
                    ft.FilledButton(
                        "Delete my profile and data",
                        key="settings-delete-profile",
                        icon=ft.Icons.DELETE_FOREVER,
                        on_click=lambda _: _confirm_delete_profile(controller),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        ],
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )


def _confirm_delete_profile(controller: "AppController") -> None:
    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Delete this profile permanently?"),
        content=ft.Text(
            "All habits and completion history for this profile will be removed. "
            "This cannot be undone."
        ),
    )

    def delete(_: ft.ControlEvent) -> None:
        profile_id = controller.state.profile_id
        controller.settings.delete_profile(profile_id)
        controller.page.close(dialog)
        controller.logout()

    dialog.actions = [
        ft.TextButton("Cancel", on_click=lambda _: controller.page.close(dialog)),
        ft.FilledButton("Delete permanently", on_click=delete),
    ]
    controller.page.open(dialog)
