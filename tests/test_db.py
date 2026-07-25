"""Database path configuration tests."""

from pathlib import Path

from habit_tracker.data.db import DB_PATH_ENV, get_db_path


def test_db_path_can_be_overridden_for_isolated_runs(
    monkeypatch, tmp_path: Path
) -> None:
    test_db = tmp_path / "ui-test.db"
    monkeypatch.setenv(DB_PATH_ENV, str(test_db))

    assert get_db_path() == test_db
