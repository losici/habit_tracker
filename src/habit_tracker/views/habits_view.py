"""Habit create/edit/archive/delete/list UI."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

import flet as ft

from habit_tracker.models import Frequency, Habit
from habit_tracker.services.habit_service import HabitError

if TYPE_CHECKING:
    from habit_tracker.router import AppController

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def build_habits_view(controller: "AppController") -> ft.Control:
    active = controller.habits.list_active(controller.state.profile_id)
    archived = controller.habits.list_archived(controller.state.profile_id)

    active_controls: list[ft.Control] = []
    for index, habit in enumerate(active):
        habit_id = _habit_id(habit)
        active_controls.append(
            ft.Card(
                content=ft.ListTile(
                    leading=ft.Icon(ft.Icons.CHECK_CIRCLE, color=habit.color),
                    title=ft.Text(habit.name, weight=ft.FontWeight.W_600),
                    subtitle=ft.Text(_schedule_label(habit)),
                    trailing=ft.Row(
                        [
                            ft.IconButton(
                                ft.Icons.ARROW_UPWARD,
                                tooltip="Move up",
                                disabled=index == 0,
                                on_click=lambda _, i=index: _move(
                                    controller, active, i, -1
                                ),
                            ),
                            ft.IconButton(
                                ft.Icons.ARROW_DOWNWARD,
                                tooltip="Move down",
                                disabled=index == len(active) - 1,
                                on_click=lambda _, i=index: _move(
                                    controller, active, i, 1
                                ),
                            ),
                            ft.IconButton(
                                ft.Icons.EDIT,
                                tooltip="Edit",
                                on_click=lambda _, h=habit: _open_habit_dialog(
                                    controller, h
                                ),
                            ),
                            ft.IconButton(
                                ft.Icons.ARCHIVE,
                                tooltip="Archive",
                                on_click=lambda _, hid=habit_id: _archive(
                                    controller, hid
                                ),
                            ),
                            ft.IconButton(
                                ft.Icons.DELETE_OUTLINE,
                                tooltip="Delete",
                                on_click=lambda _, hid=habit_id: _confirm_delete(
                                    controller, hid
                                ),
                            ),
                        ],
                        tight=True,
                    ),
                )
            )
        )

    if not active_controls:
        active_controls.append(
            ft.Container(
                padding=32,
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.ADD_TASK, size=44),
                        ft.Text("No active habits yet", size=20),
                        ft.Text("Create one to start your daily checklist."),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            )
        )

    archived_controls: list[ft.Control] = []
    for habit in archived:
        habit_id = _habit_id(habit)
        archived_controls.append(
            ft.ListTile(
                leading=ft.Icon(ft.Icons.ARCHIVE_OUTLINED),
                title=ft.Text(habit.name),
                subtitle=ft.Text(_schedule_label(habit)),
                trailing=ft.Row(
                    [
                        ft.IconButton(
                            ft.Icons.UNARCHIVE,
                            tooltip="Restore",
                            on_click=lambda _, hid=habit_id: _restore(
                                controller, hid
                            ),
                        ),
                        ft.IconButton(
                            ft.Icons.DELETE_OUTLINE,
                            tooltip="Delete permanently",
                            on_click=lambda _, hid=habit_id: _confirm_delete(
                                controller, hid
                            ),
                        ),
                    ],
                    tight=True,
                ),
            )
        )

    return ft.Column(
        [
            ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(
                                "Your habits",
                                size=24,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.Text(
                                "Create routines and choose when they are due.",
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                        spacing=2,
                    ),
                    ft.FilledButton(
                        "Add habit",
                        key="habits-add",
                        icon=ft.Icons.ADD,
                        on_click=lambda _: _open_habit_dialog(controller),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.ListView(
                controls=[
                    *active_controls,
                    ft.Divider(),
                    ft.ExpansionTile(
                        title=ft.Text(f"Archived ({len(archived_controls)})"),
                        controls=archived_controls
                        or [ft.ListTile(title=ft.Text("No archived habits"))],
                    ),
                ],
                spacing=8,
                expand=True,
            ),
        ],
        expand=True,
    )


def _open_habit_dialog(
    controller: "AppController", habit: Optional[Habit] = None
) -> None:
    # data= instead of key=: TextField key drops focus while typing (BUG-008).
    name = ft.TextField(
        data="habit-dialog-name",
        label="Name",
        value=habit.name if habit else "",
    )
    color = ft.TextField(
        data="habit-dialog-color",
        label="Color (hex)",
        value=habit.color if habit else "#4F46E5",
    )
    icon = ft.TextField(
        data="habit-dialog-icon",
        label="Icon name",
        value=habit.icon if habit else "check_circle",
    )
    frequency = ft.Dropdown(
        key="habit-dialog-frequency",
        label="Frequency",
        value=(habit.frequency.value if habit else Frequency.DAILY.value),
        options=[
            ft.DropdownOption(key=Frequency.DAILY.value, text="Daily"),
            ft.DropdownOption(
                key=Frequency.WEEKLY.value, text="Specific weekdays"
            ),
        ],
    )
    weekday_boxes = [
        ft.Checkbox(
            key=f"habit-dialog-weekday-{label.lower()}",
            label=label,
            semantics_label=f"Schedule on {label}",
            value=bool(habit and index in habit.weekdays),
        )
        for index, label in enumerate(WEEKDAYS)
    ]
    # Two fixed rows keep Sat/Sun inside the dialog hit area (wrapping a
    # single Row overflowed AlertDialog content and made weekends untoggleable).
    weekday_section = ft.Column(
        [
            ft.Row(weekday_boxes[:5], spacing=4),
            ft.Row(weekday_boxes[5:], spacing=4),
        ],
        spacing=0,
        tight=True,
        visible=bool(habit and habit.frequency == Frequency.WEEKLY),
    )
    error = ft.Text(color=ft.Colors.ERROR)

    def frequency_changed(_: ft.ControlEvent) -> None:
        weekday_section.visible = frequency.value == Frequency.WEEKLY.value
        controller.page.update()

    frequency.on_change = frequency_changed

    dialog = ft.AlertDialog(
        modal=True,
        scrollable=True,
        title=ft.Text("Edit habit" if habit else "Add habit"),
    )

    def save(_: ft.ControlEvent) -> None:
        selected_days = {
            index for index, checkbox in enumerate(weekday_boxes) if checkbox.value
        }
        try:
            if habit:
                controller.habits.edit(
                    controller.state.profile_id,
                    _habit_id(habit),
                    name=name.value or "",
                    color=color.value or "",
                    icon=icon.value or "",
                    frequency=frequency.value or Frequency.DAILY.value,
                    weekdays=selected_days,
                )
            else:
                controller.habits.create(
                    controller.state.profile_id,
                    name.value or "",
                    color=color.value or "",
                    icon=icon.value or "",
                    frequency=frequency.value or Frequency.DAILY.value,
                    weekdays=selected_days,
                )
        except HabitError as exc:
            error.value = str(exc)
            controller.page.update()
            return
        controller.page.close(dialog)
        controller.refresh()

    dialog.content = ft.Column(
        [name, color, icon, frequency, weekday_section, error],
        tight=True,
        width=460,
    )
    dialog.actions = [
        ft.TextButton(
            "Cancel",
            key="habit-dialog-cancel",
            on_click=lambda _: controller.page.close(dialog),
        ),
        ft.FilledButton("Save", key="habit-dialog-save", on_click=save),
    ]
    controller.page.open(dialog)


def _move(
    controller: "AppController", habits: list[Habit], index: int, offset: int
) -> None:
    ids = [_habit_id(habit) for habit in habits]
    target = index + offset
    ids[index], ids[target] = ids[target], ids[index]
    controller.habits.reorder(controller.state.profile_id, ids)
    controller.refresh()


def _archive(controller: "AppController", habit_id: int) -> None:
    controller.habits.archive(controller.state.profile_id, habit_id)
    controller.refresh()


def _restore(controller: "AppController", habit_id: int) -> None:
    controller.habits.restore(controller.state.profile_id, habit_id)
    controller.refresh()


def _confirm_delete(controller: "AppController", habit_id: int) -> None:
    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Delete habit permanently?"),
        content=ft.Text("Its complete check-in history will also be deleted."),
    )

    def delete(_: ft.ControlEvent) -> None:
        controller.habits.delete(controller.state.profile_id, habit_id)
        controller.page.close(dialog)
        controller.refresh()

    dialog.actions = [
        ft.TextButton("Cancel", on_click=lambda _: controller.page.close(dialog)),
        ft.FilledButton("Delete", icon=ft.Icons.DELETE, on_click=delete),
    ]
    controller.page.open(dialog)


def _schedule_label(habit: Habit) -> str:
    if habit.frequency == Frequency.DAILY:
        return "Every day"
    return " • ".join(WEEKDAYS[index] for index in sorted(habit.weekdays))


def _habit_id(habit: Habit) -> int:
    if habit.id is None:
        raise RuntimeError("A persisted habit is missing its id.")
    return habit.id
