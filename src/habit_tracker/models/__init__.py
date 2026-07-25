"""Domain models: plain dataclasses passed between layers.

Weekday convention matches Python's ``date.weekday()``: Monday=0 ... Sunday=6.
Weekly frequencies are stored in SQLite as a 7-bit mask (bit i set => due on
weekday i).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Optional

DEFAULT_COLOR = "#4F46E5"
DEFAULT_ICON = "check_circle"


class Frequency(str, Enum):
    """How often a habit is due."""

    DAILY = "daily"
    WEEKLY = "weekly"  # due only on specific weekdays


def weekdays_to_mask(weekdays: frozenset[int] | set[int] | list[int]) -> int:
    """Pack a set of weekday indices (0-6) into a 7-bit mask."""
    mask = 0
    for d in weekdays:
        if not 0 <= d <= 6:
            raise ValueError(f"weekday out of range 0..6: {d}")
        mask |= 1 << d
    return mask


def mask_to_weekdays(mask: int) -> frozenset[int]:
    """Unpack a 7-bit mask into a frozenset of weekday indices (0-6)."""
    return frozenset(i for i in range(7) if mask & (1 << i))


@dataclass
class Profile:
    """A local, password-protected account (one per person on the device)."""

    id: Optional[int]
    username: str
    password_hash: str
    password_salt: str
    created_at: Optional[datetime] = None


@dataclass(frozen=True)
class ProfileSettings:
    """Preferences persisted independently for each local profile."""

    profile_id: int
    week_start: int = 0


@dataclass
class Habit:
    """A habit the user tracks."""

    id: Optional[int]
    profile_id: int
    name: str
    color: str = DEFAULT_COLOR
    icon: str = DEFAULT_ICON
    frequency: Frequency = Frequency.DAILY
    weekdays: frozenset[int] = field(default_factory=frozenset)
    sort_order: int = 0
    archived: bool = False
    archived_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    def is_scheduled_on(self, day: date) -> bool:
        """Whether the configured frequency schedules this habit on ``day``."""
        if self.frequency == Frequency.DAILY:
            return True
        return day.weekday() in self.weekdays

    def is_due_on(self, day: date) -> bool:
        """Whether this habit is scheduled on ``day`` (ignores completion).

        Archived habits are never due. Daily habits are due every day; weekly
        habits are due only on their configured weekdays.
        """
        if self.archived:
            return False
        return self.is_scheduled_on(day)


@dataclass
class Completion:
    """A single check-in: one habit marked done on one calendar day."""

    id: Optional[int]
    habit_id: int
    day: date
    created_at: Optional[datetime] = None
