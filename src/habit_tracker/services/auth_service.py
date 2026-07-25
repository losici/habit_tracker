"""Authentication for local accounts.

Passwords are never stored in plaintext. We use PBKDF2-HMAC-SHA256 with a
per-account random salt. The stored hash records its iteration count as
``"<iterations>$<hex-digest>"`` so the work factor can be raised later without
breaking existing accounts.

This module is UI-agnostic: it returns ``AuthOutcome`` objects and never imports
Flet. A brute-force guard adds a lockout delay after repeated failures.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from typing import Callable, Optional

from habit_tracker.data.repositories import ProfileRepo
from habit_tracker.models import Profile

MIN_PASSWORD_LENGTH = 8
DEFAULT_ITERATIONS = 200_000
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 30.0


def hash_password(
    password: str, salt: Optional[str] = None, iterations: int = DEFAULT_ITERATIONS
) -> tuple[str, str]:
    """Return ``(stored_hash, salt)`` for a password.

    ``stored_hash`` is ``"<iterations>$<hex>"``; ``salt`` is hex. When ``salt``
    is omitted a new random 16-byte salt is generated (registration path).
    """
    if salt is None:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations
    )
    return f"{iterations}${dk.hex()}", salt


def verify_password(password: str, stored_hash: str, salt: str) -> bool:
    """Constant-time check of ``password`` against a stored hash."""
    try:
        iterations_str, _ = stored_hash.split("$", 1)
        iterations = int(iterations_str)
    except (ValueError, AttributeError):
        return False
    candidate, _ = hash_password(password, salt=salt, iterations=iterations)
    return hmac.compare_digest(candidate, stored_hash)


@dataclass
class AuthOutcome:
    """Result of a register/login attempt."""

    success: bool
    profile: Optional[Profile] = None
    error: Optional[str] = None
    retry_after_seconds: float = 0.0


class AuthService:
    """Register and authenticate local profiles, with a brute-force guard.

    ``time_fn`` is injectable so tests can control the lockout clock.
    """

    def __init__(
        self,
        profiles: ProfileRepo,
        time_fn: Callable[[], float] = time.monotonic,
        max_failed_attempts: int = MAX_FAILED_ATTEMPTS,
        lockout_seconds: float = LOCKOUT_SECONDS,
    ) -> None:
        self.profiles = profiles
        self._time = time_fn
        self._max_failed = max_failed_attempts
        self._lockout = lockout_seconds
        self._failures: dict[str, int] = {}
        self._locked_until: dict[str, float] = {}

    def list_profiles(self) -> list[Profile]:
        """All local profiles (for the login/profile picker)."""
        return self.profiles.list_all()

    def has_any_profile(self) -> bool:
        return self.profiles.count() > 0

    def register(self, username: str, password: str, confirm: str) -> AuthOutcome:
        username = (username or "").strip()
        if not username:
            return AuthOutcome(False, error="Please enter a username.")
        if len(password) < MIN_PASSWORD_LENGTH:
            return AuthOutcome(
                False,
                error=f"Password must be at least {MIN_PASSWORD_LENGTH} characters.",
            )
        if password != confirm:
            return AuthOutcome(False, error="Passwords do not match.")
        if self.profiles.get_by_username(username) is not None:
            return AuthOutcome(False, error="That username is already taken.")

        stored_hash, salt = hash_password(password)
        profile = self.profiles.create(username, stored_hash, salt)
        return AuthOutcome(True, profile=profile)

    def authenticate(self, username: str, password: str) -> AuthOutcome:
        username = (username or "").strip()

        remaining = self._lock_remaining(username)
        if remaining > 0:
            return AuthOutcome(
                False,
                error="Too many attempts. Please wait a moment and try again.",
                retry_after_seconds=remaining,
            )

        profile = self.profiles.get_by_username(username)
        # Verify even when the profile is missing is unnecessary here; we return a
        # non-specific error either way so the UI never reveals which field failed.
        if profile is None or not verify_password(
            password, profile.password_hash, profile.password_salt
        ):
            return self._register_failure(username)

        self._reset_failures(username)
        return AuthOutcome(True, profile=profile)

    def _lock_remaining(self, username: str) -> float:
        until = self._locked_until.get(username)
        if until is None:
            return 0.0
        remaining = until - self._time()
        if remaining <= 0:
            # Lock expired: clear it and the failure counter.
            self._reset_failures(username)
            return 0.0
        return remaining

    def _register_failure(self, username: str) -> AuthOutcome:
        self._failures[username] = self._failures.get(username, 0) + 1
        retry_after = 0.0
        if self._failures[username] >= self._max_failed:
            self._locked_until[username] = self._time() + self._lockout
            retry_after = self._lockout
        return AuthOutcome(
            False,
            error="Invalid username or password.",
            retry_after_seconds=retry_after,
        )

    def _reset_failures(self, username: str) -> None:
        self._failures.pop(username, None)
        self._locked_until.pop(username, None)
