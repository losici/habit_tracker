# Habit Tracker — Manual Testing Bug List

This document records bugs found during manual testing. Add findings here first; create a separate fix plan after the testing pass is complete.

Use the stable view/state and dialog IDs from
[`ui-views.md`](ui-views.md) to identify exactly where a UI problem occurs.

## Status values

- `Open`: recorded but not yet investigated
- `Confirmed`: reproduced and understood
- `In progress`: a fix is being implemented
- `Ready to verify`: fixed and awaiting manual retest
- `Closed`: the fix was verified
- `Cannot reproduce`: the reported behavior could not be reproduced

## Bugs

### BUG-001 — Login fails on Welcome Back screen (SQLite thread error)

- **Status:** Ready to verify
- **Severity:** Critical
- **Area:** Login
- **View/state ID:** Welcome Back / login screen (`login_view`)
- **Connection/action:** Welcome Back → Login → authenticate
- **Environment:** Development (Poetry / Flet on Windows)
- **Starting state:** At least one existing profile; app shows the Welcome Back login screen
- **Steps to reproduce:**
  1. Launch the app when a profile already exists (Welcome Back screen).
  2. Enter a valid username and password.
  3. Click Login.
- **Expected:** User is authenticated and navigated into the app.
- **Actual:** Login fails. Terminal shows `sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread.` The connection was created in one thread and reused from another during `authenticate` → `profiles.get_by_username`.
- **Frequency:** Always (reported during manual testing)
- **Notes or evidence:**
  - Stack: `login_view.py` (`login`) → `auth_service.py` (`authenticate`) → `repositories.py` (`get_by_username`) → `self.conn.execute(...)`
  - Error: `ProgrammingError('SQLite objects created in a thread can only be used in that same thread. The object was created in thread id 28948 and this is thread id 21040.')`
  - Likely cause: shared SQLite connection is not thread-safe across Flet event-handler threads.
  - **Fix:** `db.connect` now opens with `check_same_thread=False`. Login/register handlers also show an inline error if an unexpected exception occurs.

### BUG-002 — Welcome Back profile field is dropdown-only; cannot type another profile name

- **Status:** Open
- **Severity:** Medium
- **Area:** Login
- **View/state ID:** `AUTH-LOGIN`
- **Connection/action:** `AUTH-LOGIN` → Profile control
- **Environment:** Development (Poetry / Flet on Windows)
- **Starting state:** At least one local profile exists; Welcome Back screen is shown
- **Steps to reproduce:**
  1. Open the Welcome Back (`AUTH-LOGIN`) screen.
  2. Open the profile menu/list.
  3. Try to clear the selection or type a different profile name that is not in the list.
- **Expected:** User can select a blank/empty option or type another profile name (not only choose from existing profiles).
- **Actual:** The control only lists the already-created profile(s). There is no blank option and no way to type a different profile name.
- **Frequency:** Always
- **Notes or evidence:**
  - Observed on `AUTH-LOGIN` profile dropdown.
  - Spec currently shows a Profile dropdown of existing profiles plus a separate "Create another profile" link to `AUTH-REGISTER`. Confirm during fix planning whether free typing is required, or whether create-another-profile is the intended path and the UI/copy needs clarifying.

### BUG-003 — After creating a profile, subsequent login is impossible (app is stuck)

- **Status:** Ready to verify
- **Severity:** Critical
- **Area:** Login
- **View/state ID:** `AUTH-REGISTER` → `AUTH-LOGIN`
- **Connection/action:** Create profile → later attempt Login on Welcome Back
- **Environment:** Development (Poetry / Flet on Windows)
- **Starting state:** A new local profile was just created with a password; user is no longer in the first-run auto-login session
- **Steps to reproduce:**
  1. Create a new profile with username and password (`AUTH-REGISTER`).
  2. Leave or log out so the Welcome Back / login screen is shown again.
  3. Select the profile, enter the password, and try to log in.
- **Expected:** Login succeeds and the user reaches the authenticated app (e.g. Today).
- **Actual:** Login does not work. The app only entered authenticated use on the very first creation/session; afterward it is not possible to log in again, so testing cannot proceed past auth.
- **Frequency:** Always (after first session)
- **Notes or evidence:**
  - Blocks all further manual testing of authenticated screens.
  - **Investigation (same root cause as BUG-001):** One shared `sqlite3.Connection` is opened in `app.main` via `db.connect()` with default `check_same_thread=True`, then reused by all repos. Flet runs the Login `on_click` handler on a different thread than the one that created the connection, so `authenticate` → `ProfileRepo.get_by_username` → `conn.execute` raises `sqlite3.ProgrammingError`.
  - **Why the UI looks “stuck”:** `login_view.login` does not catch that exception. The handler aborts before `login_error` is set / `page.update()`, so nothing changes on screen (failure only appears in the terminal — see BUG-001 stack).
  - **Why first-create can still enter the app:** Register never calls `authenticate`. On success it does `complete_login(outcome.profile)` with the `Profile` already returned from `profiles.create`, then navigates to `/today`. Re-entry after logout/restart always goes through the Login button → `authenticate`, which is the path that fails.
  - **Fix (shared with BUG-001):** `db.connect` uses `check_same_thread=False`; login/register show an inline error on unexpected exceptions.

### BUG-004 — Add Habit: Saturday and Sunday cannot be selected for specific weekdays

- **Status:** Ready to verify
- **Severity:** High
- **Area:** Habits
- **View/state ID:** `DIALOG-HABIT-ADD`
- **Connection/action:** `HABITS-LIST` / `HABITS-EMPTY` → Add habit → Specific weekdays
- **Environment:** Development (Poetry / Flet on Windows)
- **Starting state:** Authenticated; Add Habit dialog open with frequency set to specific weekdays
- **Steps to reproduce:**
  1. Open Add Habit (`DIALOG-HABIT-ADD`).
  2. Choose frequency “Specific weekdays” (or equivalent).
  3. Try to check Saturday and Sunday.
- **Expected:** All seven weekdays (Mon–Sun) can be toggled on and off.
- **Actual:** Monday–Friday can be selected. Saturday and Sunday do not change state when clicked/checked.
- **Frequency:** Always
- **Notes or evidence:**
  - Weekend days appear in the UI but are non-interactive / do not update visual state.
  - **Investigation — not a domain/storage bug:** `WEEKDAYS` builds seven equal checkboxes (Mon=0 … Sun=6). `HabitService` accepts weekdays `0..6`; `weekdays_to_mask` / SQLite `weekdays_mask` round-trip Sat/Sun correctly (mask bit 5 and 6). Tests already create Saturday-only habits via the service layer.
  - **Root cause (UI layout):** In `_open_habit_dialog`, the seven checkboxes sit in `ft.Row(..., wrap=True)` inside a fixed-width (`460`) non-scrolling `ft.Column` used as `AlertDialog` content, and the dialog does not set `scrollable=True`. Mon–Fri fit on the first wrapped line; Sat/Sun wrap to a second line that overflows the dialog content area. Flutter/Flet AlertDialog content that overflows is clipped and typically not hittable, which matches “visible but cannot toggle.”
  - **Save path is fine if values were set:** `selected_days` enumerates all `weekday_boxes`; once Sat/Sun can be checked, persistence would work.
  - **Fix:** Weekday checkboxes use two fixed rows (Mon–Fri, Sat–Sun) and `AlertDialog(scrollable=True)` so weekends stay inside the dialog hit area. Same dialog path covers `DIALOG-HABIT-EDIT`.

### BUG-005 — Past calendar days do not show tracked habits for retroactive check-in

- **Status:** Ready to verify
- **Severity:** High
- **Area:** Today
- **View/state ID:** `TODAY-EMPTY` (possibly should be `TODAY-LIST` for past days within the window)
- **Connection/action:** `/today` → previous-day navigation → Add a habit → `HABITS-LIST`
- **Environment:** Development (Poetry / Flet on Windows)
- **Starting state:** At least one active habit already created; user is on Today and navigates to a past day within the retroactive window
- **Steps to reproduce:**
  1. Create and track at least one habit.
  2. On the Today calendar, go to a past day.
  3. Look for the habit already being tracked and try to mark it.
  4. If the empty state is shown, click “Add a habit.”
- **Expected:** Existing habits that were due on that past day appear so the user can complete/undo them (retroactive check-in within the allowed window).
- **Actual:** The already-tracked habit is not shown on the past day. Clicking “Add a habit” navigates to the Habits list screen instead of allowing check-in for an existing tracked habit.
- **Frequency:** Always (reported during manual testing)
- **Notes or evidence:**
  - User intent is retroactive completion of an existing habit, not creating a new habit.
  - Current empty-state link to `HABITS-LIST` matches the `TODAY-EMPTY` wireframe for “create a habit,” but is misleading when the user already has habits and expects them on past days.
  - **Investigation — primary cause (creation-date filter):** `TodayService.get_day` only includes a habit when `habit.created_at.date() <= target` (and `is_due_on`). Toggle/`set_done` also call `_require_not_before_creation`, which rejects check-ins before the habit’s creation date. Habits created during the same testing session therefore never appear on any past day, so the view falls through to `TODAY-EMPTY` even though active habits exist. Day navigation itself works (`move_today` updates `today_day` and refreshes).
  - **Product decision:** PRD C3 now explicitly requires a currently active habit to be checkable on any frequency-scheduled day within the retroactive window, including days before the habit was created. The creation-date guards therefore violate the requirement and must be removed; pre-creation retroactive completions must also count toward streaks and stats.
  - **Fix:** Removed creation-date filtering and `_require_not_before_creation` from `TodayService`. Streaks and weekly stats count pre-creation completions without treating other pre-creation days as misses. Unit tests cover the Today/streak/stats paths.
  - **Secondary causes (can also yield empty past days):** weekly frequency (habit not scheduled on that weekday); previously also BUG-004 (weekend weekdays may never be saved).

## Bug entry template

### BUG-XXX — Short description

- **Status:** Open
- **Severity:** Critical / High / Medium / Low
- **Area:** Login / Habits / Today / Stats / Settings / Other
- **View/state ID:** For example, `TODAY-READONLY` or `DIALOG-HABIT-EDIT`
- **Connection/action:** For example, `HABITS-LIST` → Edit → `DIALOG-HABIT-EDIT`
- **Environment:** Development / Packaged app; OS and version if relevant
- **Starting state:** Relevant profiles, habits, selected date/week, and data
- **Steps to reproduce:**
  1. 
  2. 
  3. 
- **Expected:** 
- **Actual:** 
- **Frequency:** Always / Sometimes / Once
- **Notes or evidence:** 

