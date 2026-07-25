from habit_tracker.services.auth_service import (
    AuthService,
    hash_password,
    verify_password,
)


def test_password_hash_round_trip_uses_unique_salts():
    first_hash, first_salt = hash_password("correct horse")
    second_hash, second_salt = hash_password("correct horse")

    assert first_salt != second_salt
    assert first_hash != second_hash
    assert verify_password("correct horse", first_hash, first_salt)
    assert not verify_password("wrong", first_hash, first_salt)


def test_register_validates_username_password_and_uniqueness(repos):
    auth = AuthService(repos.profiles)

    assert auth.register("", "password123", "password123").success is False
    assert auth.register("sara", "short", "short").success is False
    assert auth.register("sara", "password123", "different").success is False

    ok = auth.register("sara", "password123", "password123")
    assert ok.success and ok.profile is not None
    assert auth.register("sara", "password123", "password123").success is False


def test_authenticate_hides_which_credential_failed(repos):
    auth = AuthService(repos.profiles)
    auth.register("sara", "password123", "password123")

    wrong_password = auth.authenticate("sara", "nope")
    unknown_user = auth.authenticate("ghost", "password123")

    assert wrong_password.error == "Invalid username or password."
    assert unknown_user.error == "Invalid username or password."


def test_failed_attempts_trigger_then_release_lockout(repos):
    clock = {"t": 1000.0}
    auth = AuthService(
        repos.profiles,
        time_fn=lambda: clock["t"],
        max_failed_attempts=3,
        lockout_seconds=30.0,
    )
    auth.register("sara", "password123", "password123")

    assert auth.authenticate("sara", "x").retry_after_seconds == 0
    assert auth.authenticate("sara", "x").retry_after_seconds == 0
    locked = auth.authenticate("sara", "x")
    assert locked.retry_after_seconds == 30.0

    during = auth.authenticate("sara", "password123")
    assert during.success is False
    assert during.retry_after_seconds > 0

    clock["t"] += 31.0
    assert auth.authenticate("sara", "password123").success is True
