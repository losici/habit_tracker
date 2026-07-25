"""Playwright fixtures for an isolated Flet web app."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Page

ROOT = Path(__file__).resolve().parents[1]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_until_ready(url: str, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Flet test server exited with code {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1):
                return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.2)
    raise RuntimeError("Flet test server did not start within 30 seconds")


@pytest.fixture
def app_url(tmp_path: Path) -> Iterator[str]:
    """Start one app server and temporary database per UI test."""
    port = _free_port()
    url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env.update(
        {
            "FLET_FORCE_WEB_SERVER": "true",
            "FLET_SERVER_PORT": str(port),
            "HABIT_TRACKER_DB_PATH": str(tmp_path / "habit_tracker.db"),
            "PYTHONPATH": str(ROOT / "src"),
        }
    )
    log_path = tmp_path / "flet-server.log"
    log = log_path.open("wb")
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
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        log.close()


@pytest.fixture
def app_page(page: Page, app_url: str) -> Page:
    """Open Flet and enable Flutter's browser accessibility tree."""
    page.goto(app_url)
    semantics = page.locator("flt-semantics-placeholder")
    semantics.wait_for(state="attached", timeout=20_000)
    page.wait_for_timeout(1_000)
    semantics.evaluate("(element) => element.click()")
    page.locator("flt-semantics").first.wait_for(state="attached", timeout=10_000)
    return page
