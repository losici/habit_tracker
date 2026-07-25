"""Per-profile settings and local-data management."""

from __future__ import annotations

from pathlib import Path

from habit_tracker.data.db import get_db_path
from habit_tracker.data.repositories import ProfileRepo, SettingsRepo
from habit_tracker.models import ProfileSettings


class SettingsError(Exception):
    """A settings operation is invalid."""


class SettingsService:
    def __init__(
        self,
        profiles: ProfileRepo,
        settings: SettingsRepo,
        db_path: Path | None = None,
    ) -> None:
        self.profiles = profiles
        self.settings = settings
        self._db_path = db_path

    def get(self, profile_id: int) -> ProfileSettings:
        self._require_profile(profile_id)
        return self.settings.get(profile_id)

    def set_week_start(
        self, profile_id: int, week_start: int
    ) -> ProfileSettings:
        self._require_profile(profile_id)
        if not 0 <= week_start <= 6:
            raise SettingsError("Week start must be an integer from 0 to 6.")
        return self.settings.set_week_start(profile_id, week_start)

    def data_location(self) -> Path:
        return self._db_path or get_db_path()

    def delete_profile(self, profile_id: int) -> None:
        """Delete a profile; foreign-key cascades remove all of its data."""
        self._require_profile(profile_id)
        self.profiles.delete(profile_id)

    def _require_profile(self, profile_id: int) -> None:
        if self.profiles.get(profile_id) is None:
            raise SettingsError("Profile not found.")
