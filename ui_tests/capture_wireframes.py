"""Capture the implemented UI states as a PNG wireframe catalog.

Run with:
    poetry run python ui_tests/capture_wireframes.py
"""

from __future__ import annotations

import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from playwright.sync_api import Locator, Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "imgs" / "wireframes"
DOCUMENT_PATH = ROOT / "docs" / "wireframes.md"
VIEWPORT = {"width": 1000, "height": 700}


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_until_ready(url: str, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Flet server exited with code {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1):
                return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.2)
    raise RuntimeError("Flet server did not start within 30 seconds")


@contextmanager
def _app_server(scenario: str) -> Iterator[str]:
    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory(prefix="habit-wireframes-") as temp_dir:
        temp_path = Path(temp_dir)
        env = os.environ.copy()
        env.update(
            {
                "FLET_FORCE_WEB_SERVER": "true",
                "FLET_SERVER_PORT": str(port),
                "HABIT_TRACKER_DB_PATH": str(temp_path / "habit_tracker.db"),
                "HABIT_TRACKER_UI_SCENARIO": scenario,
                "PYTHONPATH": str(ROOT / "src"),
            }
        )
        log_path = temp_path / "flet-server.log"
        with log_path.open("wb") as log:
            process = subprocess.Popen(
                [sys.executable, str(ROOT / "ui_tests" / "app_runner.py")],
                cwd=ROOT,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            try:
                _wait_until_ready(url, process)
                yield url
            finally:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                        capture_output=True,
                        check=False,
                    )
                else:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                process.wait(timeout=5)
                if process.returncode not in (0, -15, 1):
                    raise RuntimeError(log_path.read_text(errors="replace"))


def _open_app(
    page: Page, url: str, ready_control: Callable[[Page], Locator]
) -> None:
    page.goto(url)
    semantics = page.locator("flt-semantics-placeholder")
    semantics.wait_for(state="attached", timeout=20_000)
    page.wait_for_timeout(1_000)
    semantics.evaluate("(element) => element.click()")
    page.locator("flt-semantics").first.wait_for(state="attached", timeout=10_000)
    ready_control(page).wait_for(timeout=10_000)


def _capture(
    page: Page,
    records: list[tuple[str, str, str]],
    section: str,
    filename: str,
    description: str,
) -> None:
    page.wait_for_timeout(300)
    page.screenshot(path=OUTPUT_DIR / filename, full_page=False)
    records.append((section, filename, description))
    print(f"Captured {filename}")


def _capture_registration(
    page: Page, records: list[tuple[str, str, str]]
) -> None:
    with _app_server("register") as url:
        _open_app(
            page, url, lambda current: current.get_by_role(
                "button", name="Create profile"
            )
        )
        _capture(
            page,
            records,
            "Authentication",
            "auth-register.png",
            "First-run registration form when no local profile exists.",
        )
        page.get_by_role("button", name="Create profile").click()
        _capture(
            page,
            records,
            "Authentication",
            "auth-register-error.png",
            "Registration form with inline validation feedback.",
        )


def _capture_login(page: Page, records: list[tuple[str, str, str]]) -> None:
    with _app_server("login") as url:
        _open_app(
            page,
            url,
            lambda current: current.get_by_role("button", name="Log in"),
        )
        _capture(
            page,
            records,
            "Authentication",
            "auth-login.png",
            "Login form for an existing local profile.",
        )
        page.get_by_role("button", name="Log in").click()
        _capture(
            page,
            records,
            "Authentication",
            "auth-login-error.png",
            "Login form with inline validation feedback.",
        )
        page.get_by_role(
            "button", name="Create another local profile"
        ).click()
        page.get_by_role("button", name="Create profile").wait_for()
        _capture(
            page,
            records,
            "Authentication",
            "auth-register-additional.png",
            "Registration form opened when another profile already exists.",
        )


def _capture_empty_states(
    page: Page, records: list[tuple[str, str, str]]
) -> None:
    with _app_server("authenticated-empty") as url:
        _open_app(
            page,
            url,
            lambda current: current.get_by_role(
                "button", name=re.compile(r"^Today Tab")
            ),
        )
        _capture(
            page,
            records,
            "Today",
            "today-empty.png",
            "Today view when no habits are scheduled.",
        )

        page.get_by_role("button", name=re.compile(r"^Habits Tab")).click()
        page.get_by_role("button", name="Add habit").wait_for()
        _capture(
            page,
            records,
            "Habits",
            "habits-empty.png",
            "Habits view before the first habit is created.",
        )

        page.get_by_role("button", name="Add habit").click()
        page.get_by_label("Name", exact=True).wait_for()
        _capture(
            page,
            records,
            "Habit dialogs",
            "dialog-habit-add-daily.png",
            "Add-habit dialog with the default daily frequency.",
        )
        page.get_by_label("Frequency").click()
        page.get_by_text("Specific weekdays", exact=True).click()
        page.get_by_role("checkbox", name="Schedule on Sat").wait_for()
        _capture(
            page,
            records,
            "Habit dialogs",
            "dialog-habit-add-weekdays.png",
            "Add-habit dialog with weekday selection visible.",
        )
        page.get_by_role("button", name="Save").click()
        _capture(
            page,
            records,
            "Habit dialogs",
            "dialog-habit-add-error.png",
            "Add-habit dialog with inline validation feedback.",
        )
        page.get_by_role("button", name="Cancel").click()

        page.get_by_role("button", name=re.compile(r"^Stats Tab")).click()
        page.wait_for_timeout(500)
        _capture(
            page,
            records,
            "Statistics",
            "stats-empty.png",
            "Weekly statistics when no habits were scheduled.",
        )

        # The app-bar gear has no accessible name in Flet 0.28, so use its
        # stable position in the fixed capture viewport.
        page.mouse.click(VIEWPORT["width"] - 20, 28)
        page.get_by_role(
            "button", name="Delete my profile and data"
        ).wait_for()
        _capture(
            page,
            records,
            "Settings",
            "settings.png",
            "Profile preferences and local-data settings.",
        )
        page.get_by_role(
            "button", name="Delete my profile and data"
        ).click()
        page.get_by_role("button", name="Delete permanently").wait_for()
        _capture(
            page,
            records,
            "Settings",
            "dialog-profile-delete.png",
            "Permanent profile-deletion confirmation.",
        )


def _capture_populated_states(
    page: Page, records: list[tuple[str, str, str]]
) -> None:
    with _app_server("populated") as url:
        _open_app(
            page,
            url,
            lambda current: current.get_by_role(
                "button", name=re.compile(r"^Today Tab")
            ),
        )
        _capture(
            page,
            records,
            "Today",
            "today-list.png",
            "Daily checklist with due habits, completion, and streak states.",
        )

        for _ in range(8):
            # Flet 0.28 does not expose the chevron tooltip to browser
            # accessibility; its position is stable in the fixed viewport.
            page.mouse.click(162, 118)
            page.wait_for_timeout(100)
        _capture(
            page,
            records,
            "Today",
            "today-readonly.png",
            "Checklist outside the seven-day retroactive editing window.",
        )

        page.get_by_role("button", name=re.compile(r"^Habits Tab")).click()
        page.get_by_role("button", name="Add habit").wait_for()
        _capture(
            page,
            records,
            "Habits",
            "habits-list.png",
            "Active habits with schedule labels and management actions.",
        )
        page.get_by_text("Archived (1)", exact=True).click()
        page.wait_for_timeout(500)
        _capture(
            page,
            records,
            "Habits",
            "habits-archived-expanded.png",
            "Habits view with the archived section expanded.",
        )

        page.mouse.click(818, 192)
        page.get_by_role("button", name="Save").wait_for()
        _capture(
            page,
            records,
            "Habit dialogs",
            "dialog-habit-edit.png",
            "Edit-habit dialog populated with existing values.",
        )
        page.get_by_role("button", name="Cancel").click()
        page.wait_for_timeout(500)

        page.mouse.click(918, 192)
        page.wait_for_timeout(500)
        _capture(
            page,
            records,
            "Habit dialogs",
            "dialog-habit-delete.png",
            "Permanent habit-deletion confirmation.",
        )
        page.get_by_role("button", name="Cancel").click()

        page.get_by_role("button", name=re.compile(r"^Stats Tab")).click()
        page.wait_for_timeout(500)
        _capture(
            page,
            records,
            "Statistics",
            "stats-week.png",
            "Weekly completion summary, trend, grid, and per-habit progress.",
        )


def _write_document(records: list[tuple[str, str, str]]) -> None:
    lines = [
        "# Habit Tracker — As-Built Wireframe Catalog",
        "",
        (
            "These PNG captures document the meaningful views and interaction "
            "states currently implemented in the application. They are "
            "high-fidelity, as-built references rather than low-fidelity design "
            "wireframes."
        ),
        "",
        f"Generated on {date.today():%B %d, %Y} at a 1000 × 700 viewport.",
        "",
        "Regenerate all images with:",
        "",
        "```powershell",
        "poetry run python ui_tests/capture_wireframes.py",
        "```",
        "",
    ]
    sections = dict.fromkeys(section for section, _, _ in records)
    for section in sections:
        lines.extend([f"## {section}", ""])
        for record_section, filename, description in records:
            if record_section != section:
                continue
            title = filename.removesuffix(".png").replace("-", " ").title()
            lines.extend(
                [
                    f"### {title}",
                    "",
                    description,
                    "",
                    f"![{title}](../imgs/wireframes/{filename})",
                    "",
                ]
            )
    DOCUMENT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for old_capture in OUTPUT_DIR.glob("*.png"):
        old_capture.unlink()

    records: list[tuple[str, str, str]] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(viewport=VIEWPORT, device_scale_factor=1)
        page = context.new_page()
        try:
            _capture_registration(page, records)
            _capture_login(page, records)
            _capture_empty_states(page, records)
            _capture_populated_states(page, records)
        finally:
            context.close()
            browser.close()

    _write_document(records)
    print(f"Wrote {len(records)} PNG files to {OUTPUT_DIR}")
    print(f"Wrote catalog to {DOCUMENT_PATH}")


if __name__ == "__main__":
    main()
