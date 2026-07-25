from datetime import date
from pathlib import Path

import pytest

from habit_tracker.services.settings_service import SettingsError, SettingsService


def test_settings_get_update_and_data_location(repos, profile, tmp_path):
    assert profile.id is not None
    db_path = tmp_path / "habit_tracker.db"
    service = SettingsService(repos.profiles, repos.settings, db_path=db_path)

    assert service.get(profile.id).week_start == 0
    updated = service.set_week_start(profile.id, 6)
    assert updated.week_start == 6
    assert service.get(profile.id).week_start == 6
    assert service.data_location() == Path(db_path)


def test_delete_profile_removes_all_related_data(
    repos, profile, habit_factory, tmp_path
):
    assert profile.id is not None
    habit = habit_factory(profile.id, created_on=date(2026, 7, 1))
    assert habit.id is not None
    repos.completions.set_done(habit.id, date(2026, 7, 20))
    service = SettingsService(
        repos.profiles, repos.settings, db_path=tmp_path / "habit_tracker.db"
    )
    service.set_week_start(profile.id, 1)

    service.delete_profile(profile.id)

    assert repos.profiles.get(profile.id) is None
    assert repos.habits.list_all(profile.id) == []
    assert repos.completions.completed_days(habit.id) == []
    with pytest.raises(SettingsError):
        service.get(profile.id)


def test_invalid_week_start_rejected(repos, profile):
    assert profile.id is not None
    service = SettingsService(repos.profiles, repos.settings)

    with pytest.raises(SettingsError):
        service.set_week_start(profile.id, 7)
