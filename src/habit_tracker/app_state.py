"""Application-wide state (session) shared across views.

Holds the open database connection and the currently logged-in profile, plus
user preferences that later screens read (e.g. the week start day). Kept
deliberately small: no external state-management library for the MVP.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Optional

from habit_tracker.models import Profile

MONDAY = 0


@dataclass
class AppState:
    conn: sqlite3.Connection
    current_profile: Optional[Profile] = None
    week_start: int = MONDAY  # 0=Monday ... 6=Sunday

    @property
    def is_authenticated(self) -> bool:
        return self.current_profile is not None

    @property
    def profile_id(self) -> int:
        if self.current_profile is None or self.current_profile.id is None:
            raise RuntimeError("No authenticated profile in the current session.")
        return self.current_profile.id

    def login(self, profile: Profile) -> None:
        self.current_profile = profile

    def logout(self) -> None:
        self.current_profile = None
