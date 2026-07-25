"""End-to-end coverage for habit weekday selection."""

import re

from playwright.sync_api import Page, expect


def test_weekend_checkboxes_can_be_selected(app_page: Page) -> None:
    expect(app_page.get_by_text("Today", exact=True).first).to_be_visible()
    app_page.get_by_role("button", name=re.compile(r"^Habits Tab")).click()
    app_page.get_by_role("button", name="Add habit").click()

    app_page.get_by_label("Frequency").click()
    app_page.get_by_text("Specific weekdays", exact=True).click()

    saturday = app_page.get_by_role("checkbox", name="Schedule on Sat")
    sunday = app_page.get_by_role("checkbox", name="Schedule on Sun")
    saturday.click()
    expect(saturday).to_be_checked()
    sunday.click()
    expect(sunday).to_be_checked()
