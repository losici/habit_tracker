"""SQLite connection management and schema initialization.

All data lives in a single SQLite file in the OS user-data directory. Profiles,
habits, and completions share the file and are isolated by ``profile_id``.

Schema migrations use SQLite's ``user_version`` pragma: each version bump has a
corresponding ``_migrate_to_vN`` step applied in order.
"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path
from typing import Optional, Union

APP_DIR_NAME = "HabitTracker"
DB_FILENAME = "habit_tracker.db"
DB_PATH_ENV = "HABIT_TRACKER_DB_PATH"
SCHEMA_VERSION = 2


def get_data_dir() -> Path:
    """Return (creating if needed) the OS-appropriate user-data directory."""
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")
    data_dir = Path(base) / APP_DIR_NAME
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_db_path() -> Path:
    """Full path to the SQLite database file.

    ``HABIT_TRACKER_DB_PATH`` overrides the normal user-data location. The UI
    test server uses this to keep test records out of the real application
    database.
    """
    override = os.environ.get(DB_PATH_ENV)
    if override:
        return Path(override)
    return get_data_dir() / DB_FILENAME


def connect(db_path: Optional[Union[str, Path]] = None) -> sqlite3.Connection:
    """Open a SQLite connection with sane defaults.

    Pass ``":memory:"`` for an ephemeral in-memory database (used by tests).
    Enables foreign keys and returns rows as ``sqlite3.Row`` (dict-like).

    ``check_same_thread=False`` is required because Flet may invoke UI event
    handlers on a different thread than the one that opened the connection
    during app startup. This is a single-user desktop app with one shared
    connection; callers should still avoid concurrent writes on that object.
    """
    path = str(db_path) if db_path is not None else str(get_db_path())
    conn = sqlite3.connect(
        path,
        detect_types=sqlite3.PARSE_DECLTYPES,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create/upgrade the schema to the current version."""
    version = conn.execute("PRAGMA user_version;").fetchone()[0]
    if version < 1:
        _migrate_to_v1(conn)
        conn.execute("PRAGMA user_version = 1;")
        version = 1
    if version < 2:
        _migrate_to_v2(conn)
        conn.execute("PRAGMA user_version = 2;")
    conn.commit()


def _migrate_to_v1(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS profiles (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            password_salt TEXT    NOT NULL,
            created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS habits (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id    INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            name          TEXT    NOT NULL,
            color         TEXT    NOT NULL DEFAULT '#4F46E5',
            icon          TEXT    NOT NULL DEFAULT 'check_circle',
            frequency     TEXT    NOT NULL DEFAULT 'daily',
            weekdays_mask INTEGER NOT NULL DEFAULT 0,
            sort_order    INTEGER NOT NULL DEFAULT 0,
            archived      INTEGER NOT NULL DEFAULT 0,
            created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_habits_profile ON habits(profile_id);

        CREATE TABLE IF NOT EXISTS completions (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            habit_id   INTEGER NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
            day        TEXT    NOT NULL,
            created_at TEXT    NOT NULL DEFAULT (datetime('now')),
            UNIQUE (habit_id, day)
        );
        CREATE INDEX IF NOT EXISTS idx_completions_habit_day
            ON completions(habit_id, day);
        """
    )


def _migrate_to_v2(conn: sqlite3.Connection) -> None:
    """Persist archive dates and per-profile UI preferences."""
    conn.executescript(
        """
        ALTER TABLE habits ADD COLUMN archived_at TEXT;

        CREATE TABLE profile_settings (
            profile_id INTEGER PRIMARY KEY
                REFERENCES profiles(id) ON DELETE CASCADE,
            week_start INTEGER NOT NULL DEFAULT 0
                CHECK (week_start BETWEEN 0 AND 6)
        );
        """
    )
