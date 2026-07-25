"""Login and local-profile registration screen."""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

if TYPE_CHECKING:
    from habit_tracker.router import AppController


def build_login_view(controller: "AppController") -> ft.View:
    profiles = controller.auth.list_profiles()
    show_register = not profiles

    login_error = ft.Text(color=ft.Colors.ERROR)
    register_error = ft.Text(color=ft.Colors.ERROR)

    profile_picker = ft.Dropdown(
        key="auth-login-profile",
        label="Profile",
        value=profiles[0].username if profiles else None,
        options=[ft.DropdownOption(key=p.username, text=p.username) for p in profiles],
        width=320,
    )
    # Use data= (not key=): a non-null TextField key makes Flet drop focus
    # after every character (BUG-008 / flet#1460).
    login_password = ft.TextField(
        data="auth-login-password",
        label="Password",
        password=True,
        can_reveal_password=True,
        width=320,
    )

    register_username = ft.TextField(
        data="auth-register-username",
        label="Username",
        width=320,
    )
    register_password = ft.TextField(
        data="auth-register-password",
        label="Password",
        password=True,
        can_reveal_password=True,
        width=320,
    )
    register_confirm = ft.TextField(
        data="auth-register-confirm-password",
        label="Confirm password",
        password=True,
        can_reveal_password=True,
        width=320,
    )

    def login(_: ft.ControlEvent) -> None:
        try:
            outcome = controller.auth.authenticate(
                profile_picker.value or "", login_password.value or ""
            )
        except Exception:
            login_error.value = "Unable to log in. Please try again."
            controller.page.update()
            raise
        if outcome.success and outcome.profile:
            controller.complete_login(outcome.profile)
            return
        login_error.value = outcome.error or "Unable to log in."
        controller.page.update()

    def register(_: ft.ControlEvent) -> None:
        try:
            outcome = controller.auth.register(
                register_username.value or "",
                register_password.value or "",
                register_confirm.value or "",
            )
        except Exception:
            register_error.value = "Unable to create profile. Please try again."
            controller.page.update()
            raise
        if outcome.success and outcome.profile:
            controller.complete_login(outcome.profile)
            return
        register_error.value = outcome.error or "Unable to create profile."
        controller.page.update()

    login_card = ft.Card(
        visible=not show_register,
        content=ft.Container(
            padding=24,
            content=ft.Column(
                [
                    ft.Text("Welcome back", size=24, weight=ft.FontWeight.BOLD),
                    profile_picker,
                    login_password,
                    login_error,
                    ft.FilledButton(
                        "Log in",
                        key="auth-login-submit",
                        icon=ft.Icons.LOGIN,
                        on_click=login,
                        width=320,
                    ),
                    ft.TextButton(
                        "Create another local profile",
                        key="auth-login-create-profile",
                        on_click=lambda _: _toggle_cards(
                            login_card, register_card, controller.page
                        ),
                    ),
                ],
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ),
    )

    register_card = ft.Card(
        visible=show_register,
        content=ft.Container(
            padding=24,
            content=ft.Column(
                [
                    ft.Text(
                        "Create a local profile",
                        size=24,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Text(
                        "Your habits stay on this device.",
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    register_username,
                    register_password,
                    register_confirm,
                    register_error,
                    ft.FilledButton(
                        "Create profile",
                        key="auth-register-submit",
                        icon=ft.Icons.PERSON_ADD,
                        on_click=register,
                        width=320,
                    ),
                    ft.TextButton(
                        "Back to login",
                        key="auth-register-back-to-login",
                        visible=bool(profiles),
                        on_click=lambda _: _toggle_cards(
                            register_card, login_card, controller.page
                        ),
                    ),
                ],
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ),
    )

    return ft.View(
        route="/login",
        controls=[
            ft.Column(
                [
                    ft.Icon(ft.Icons.CHECK_CIRCLE, size=56),
                    ft.Text("Habit Tracker", size=32, weight=ft.FontWeight.BOLD),
                    login_card,
                    register_card,
                ],
                expand=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        ],
    )


def _toggle_cards(hide: ft.Control, show: ft.Control, page: ft.Page) -> None:
    hide.visible = False
    show.visible = True
    page.update()
