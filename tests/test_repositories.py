from datetime import date
import threading

from habit_tracker.models import Frequency, Habit


def test_schema_is_current_and_foreign_keys_enabled(conn):
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 2
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_connection_can_be_used_from_another_thread(repos):
    """Flet may call UI handlers off the thread that opened the DB connection."""
    errors: list[BaseException] = []
    result: list[int] = []

    def worker() -> None:
        try:
            result.append(repos.profiles.count())
        except BaseException as exc:
            errors.append(exc)

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()

    assert errors == []
    assert result == [0]


def test_profile_delete_cascades_habits_completions_and_settings(
    repos, profile, habit_factory
):
    assert profile.id is not None
    habit = habit_factory(profile.id)
    assert habit.id is not None
    repos.completions.set_done(habit.id, date(2026, 7, 20))
    repos.settings.set_week_start(profile.id, 6)

    repos.profiles.delete(profile.id)

    assert repos.habits.get(habit.id) is None
    assert repos.completions.completed_days(habit.id) == []
    assert repos.settings.get(profile.id).week_start == 0


def test_habit_round_trip_preserves_weekday_mask_and_order(repos, profile):
    assert profile.id is not None
    first = repos.habits.create(
        Habit(
            id=None,
            profile_id=profile.id,
            name="Gym",
            frequency=Frequency.WEEKLY,
            weekdays=frozenset({0, 2, 4}),
            sort_order=0,
        )
    )
    second = repos.habits.create(
        Habit(id=None, profile_id=profile.id, name="Read", sort_order=1)
    )
    assert first.id is not None and second.id is not None

    assert repos.habits.get(first.id).weekdays == frozenset({0, 2, 4})
    repos.habits.set_order([second.id, first.id])

    assert [habit.id for habit in repos.habits.list_active(profile.id)] == [
        second.id,
        first.id,
    ]


def test_completion_writes_are_idempotent_and_toggleable(
    repos, profile, habit_factory
):
    assert profile.id is not None
    habit = habit_factory(profile.id)
    assert habit.id is not None
    day = date(2026, 7, 20)

    repos.completions.set_done(habit.id, day)
    repos.completions.set_done(habit.id, day)
    assert repos.completions.completed_days(habit.id) == [day]

    assert repos.completions.toggle(habit.id, day) is False
    assert repos.completions.is_done(habit.id, day) is False
    assert repos.completions.toggle(habit.id, day) is True


def test_completions_for_profile_are_isolated(repos, profile, habit_factory):
    assert profile.id is not None
    other = repos.profiles.create("marco", "hash", "salt")
    assert other.id is not None
    own_habit = habit_factory(profile.id, "Read")
    other_habit = habit_factory(other.id, "Walk")
    assert own_habit.id is not None and other_habit.id is not None
    day = date(2026, 7, 20)
    repos.completions.set_done(own_habit.id, day)
    repos.completions.set_done(other_habit.id, day)

    result = repos.completions.completions_for_profile(profile.id, day, day)

    assert result == {own_habit.id: {day}}


def test_settings_default_and_upsert(repos, profile):
    assert profile.id is not None
    assert repos.settings.get(profile.id).week_start == 0
    repos.settings.set_week_start(profile.id, 6)
    repos.settings.set_week_start(profile.id, 2)
    assert repos.settings.get(profile.id).week_start == 2
