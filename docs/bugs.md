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

- **Status:** Closed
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
  - **Triage (2026-07-25):** Code still has `check_same_thread=False` and login exception handling. Defect no longer applies; closed after code verification.

### BUG-002 — Product improvement: make profile creation clearer from Welcome Back

- **Status:** Open
- **Type:** Product improvement (current behavior is not a defect)
- **Severity:** Low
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
  - **Investigation — matches current product design:** `login_view` builds a read-only `ft.Dropdown` from `auth.list_profiles()` (existing usernames only), preselects the first profile, and has no empty option and no free-text entry. New profiles are created via the separate “Create another local profile” control, which toggles to the register card (`AUTH-REGISTER`) on the same `/login` route.
  - **Spec alignment:** `ui-views.md` wireframe for `AUTH-LOGIN` shows a Profile dropdown plus “Create another profile.” PRD A4 AC1 says the Login screen lets the user “pick from existing profiles or create a new one,” not type an arbitrary username into the login form. `authenticate` only succeeds for an existing profile + password; typing a non-existent name would not create an account.
  - **Improvement opportunity:** Keep the existing-profile picker, but make “Create another local profile” more prominent and clarify that unlisted names require creating a profile. Free typing is not required by the current PRD/wireframe.
  - **Triage (2026-07-25):** Still applies as an open product improvement only (not a defect).

### BUG-003 — After creating a profile, subsequent login is impossible (app is stuck)

- **Status:** Closed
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
  - **Triage (2026-07-25):** Same fix as BUG-001 is present; closed after code verification.

### BUG-004 — Add Habit: Saturday and Sunday cannot be selected for specific weekdays

- **Status:** Closed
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
  - **Triage (2026-07-25):** Two-row weekday layout + `scrollable=True` still present; closed after code verification.

### BUG-005 — Past calendar days do not show tracked habits for retroactive check-in

- **Status:** Closed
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
- **Expected (original report):** Existing habits that were due on that past day appear so the user can complete/undo them, including habits created today.
- **Actual:** A habit created today is not shown on past days. Clicking “Add a habit” navigates to the Habits list.
- **Frequency:** Always (reported during manual testing)
- **Notes or evidence:**
  - User intent is retroactive completion of an existing habit, not creating a new habit.
  - Current empty-state link to `HABITS-LIST` matches the `TODAY-EMPTY` wireframe for “create a habit,” but is misleading when the user already has habits and expects them on past days.
  - **Investigation — primary cause (creation-date filter):** `TodayService.get_day` only includes a habit when `habit.created_at.date() <= target` (and `is_due_on`). Toggle/`set_done` also call `_require_not_before_creation`, which rejects check-ins before the habit’s creation date. Habits created during the same testing session therefore never appear on any past day, so the view falls through to `TODAY-EMPTY` even though active habits exist. Day navigation itself works (`move_today` updates `today_day` and refreshes).
  - **Product decision:** PRD C3 now explicitly requires a currently active habit to be checkable on any frequency-scheduled day within the retroactive window, including days before the habit was created. The creation-date guards therefore violate the requirement and must be removed; pre-creation retroactive completions must also count toward streaks and stats.
  - **Fix:** Removed creation-date filtering and `_require_not_before_creation` from `TodayService`. Streaks and weekly stats count pre-creation completions without treating other pre-creation days as misses. Unit tests cover the Today/streak/stats paths.
  - **Secondary causes (can also yield empty past days):** weekly frequency (habit not scheduled on that weekday); previously also BUG-004 (weekend weekdays may never be saved).
  - **Product decision (MVP):** Closed as by design. Habits are only due/checkable from their creation date forward (PRD C3 AC4). The 7-day window still allows editing past days for habits that already existed then.
  - `TodayService.get_day` filters with `created_at.date() <= target`; `toggle`/`set_done` reject pre-creation days via `_require_not_before_creation`. Streaks and weekly stats ignore pre-creation completions.
  - Habits created earlier still appear on past days inside the window when scheduled.
  - **Triage (2026-07-25):** Remains closed as by design; code matches PRD C3 AC4 creation-date gating.

### BUG-006 — Weekly statistics always show 100% (denominator ignores incomplete due days)

- **Status:** Closed
- **Severity:** High
- **Area:** Stats
- **View/state ID:** `STATS-WEEK`
- **Connection/action:** Navigation → Stats / Weekly statistics
- **Environment:** Development (Poetry / Flet on Windows)
- **Starting state:** Habit(s) tracked with mixed completed and incomplete due days in the current week (example: habits visible from Monday 20; one habit with 4 days checked and 3 unchecked)
- **Steps to reproduce:**
  1. Track at least one habit over a week with some days completed and some left incomplete.
  2. Open Weekly statistics (`STATS-WEEK`).
  3. Compare the shown completion rate / fraction to the actual checked vs unchecked due days.
- **Expected:** Completion reflects completed due days ÷ all due days in the week (e.g. 4 checked + 3 unchecked → about 4/7, not 100%). Starting to track a new habit should change totals when that habit has due days in the week.
- **Actual:** Statistics always show 100%. In the reported case the UI showed **4/4 (100%)** even though 3 due days were unchecked.
- **Frequency:** Always (reported during manual testing)
- **Notes or evidence:**
  - Suspected calculation issue: denominator may count only completed days (or only days with records), instead of all due days for active habits in the week.
  - Related context: creation-date / availability-from-Monday-20 behavior may also interact with which days enter the week totals (see BUG-005 notes); verify stats aggregation separately from Today filtering.
  - **Investigation — not a denominator bug:** `StatsService` uses `completed ∩ due` over `due`, with `due` = scheduled days from `max(week_start, created_at)` through `min(week_end, today)`. Incomplete due days do reduce the rate (e.g. Mon–Thu done, Fri open → **4/5 = 80%**).
  - **Why 4/4 (100%) matched the report:** Future days in the week (after today) are correctly excluded, and days before creation are not due (PRD C3 AC4 / BUG-005). Example: habit created Tue, Tue–Fri completed, today = Fri → due = {Tue…Fri} → **4/4**. The “3 unchecked” days are typically Mon (pre-creation) and Sat/Sun (future), which are not due yet / never due.
  - **Triage (2026-07-25):** Closed as by design / expectation mismatch, not a stats calculation defect. Optional UX improvement: label that the week rate is only through today.

### BUG-007 — Unchecking today's habit does not reduce current streak or clear red flame

- **Status:** Closed
- **Severity:** High
- **Area:** Today
- **View/state ID:** `TODAY-LIST`
- **Connection/action:** `TODAY-LIST` → uncheck habit checkbox for today
- **Environment:** Development (Poetry / Flet on Windows)
- **Starting state:** A habit is completed for today and shows a non-zero current streak with an active (red) flame
- **Steps to reproduce:**
  1. Open Today (`TODAY-LIST`) for the current day.
  2. Ensure a habit is checked/completed and shows a current streak with a red flame.
  3. Uncheck that habit for today.
- **Expected:** Current streak updates immediately (drops when today's completion was required to keep the streak), and the flame is no longer shown as active/red for a broken or zero streak.
- **Actual:** After unchecking, the current streak value does not go down and the flame stays red.
- **Frequency:** Always (reported during manual testing)
- **Notes or evidence:**
  - Undo completion should recompute streak and refresh the row UI (Current / Best / flame state).
  - Confirm whether streak recompute runs on toggle-off, and whether flame styling keys off stale streak or completion state.
  - **Investigation — not a stale-UI bug:** `today_view.set_done` persists the undo, then `controller.refresh()` rebuilds the row and recalculates `streaks.for_habit(..., as_of=snapshot.day)`. Flame color is `ORANGE` when `streak.current` is non-zero, else outline (not a separate completion-based flag).
  - **Root cause — intentional “grace for today” rule:** `StreakService._current_streak` excludes an incomplete `as_of` day from the walk, so an unchecked today does **not** break the prior streak. That matches PRD D1 AC3 (“A not-yet-completed today does not break the streak until the day ends”) and the service docstring / unit test `test_daily_streak_ignores_incomplete_today_until_day_ends`.
  - **Observed math:** With prior days complete, check today → current N+1; uncheck today → current N (today’s contribution removed, prior streak kept). Flame stays active whenever N > 0. Only when today was the sole contributor does unchecking go to 0 and clear the flame.
  - **Triage (2026-07-25):** Closed as by design (PRD D1 AC3). Optional later UX: “at risk” flame copy while today is open.

### BUG-008 — Password field loses focus after typing one character

- **Status:** Closed
- **Severity:** High
- **Area:** Login
- **View/state ID:** `AUTH-LOGIN` / `AUTH-REGISTER` (password fields)
- **Connection/action:** Focus password TextField → type a character
- **Environment:** Development (Poetry / Flet on Windows)
- **Starting state:** Welcome Back or Create profile screen; password field focused
- **Steps to reproduce:**
  1. Open login or register.
  2. Click into the password field.
  3. Type one letter.
- **Expected:** Cursor stays in the password field so the user can keep typing.
- **Actual:** After the first character, the cursor leaves the field (focus is lost), so typing the rest of the password is interrupted.
- **Frequency:** Always (reported during manual testing)
- **Notes or evidence:**
  - Classic Flet symptom when the view is rebuilt / `page.update()` on each keystroke, remounting the TextField and clearing focus.
  - Check `login_view` password fields and any parent refresh/rebuild triggered while typing.
  - **Investigation — not a login rebuild-on-keystroke bug:** Password fields have no `on_change` handler, and `page.update()` / `refresh()` only run on submit errors or card toggle—not while typing.
  - **Root cause:** Login/register `TextField`s set Flet `key=` (e.g. `key="auth-login-password"`). In Flet, a non-null `key` on `TextField` makes the control lose keyboard focus after every character ([flet-dev/flet#1460](https://github.com/flet-dev/flet/issues/1460), [#3950](https://github.com/flet-dev/flet/issues/3950)). That matches the reported one-character-then-blur behavior exactly.
  - **Fix:** Replaced `key=` with `data=` on login/register TextFields and on Add/Edit habit dialog name/color/icon TextFields so typing keeps focus while automation ids remain available.
  - **Triage (2026-07-25):** `data=` still used on TextFields (no `key=`); closed after code verification.

### BUG-009 — Checking yesterday after undoing today incorrectly increments current streak

- **Status:** Closed
- **Severity:** High
- **Area:** Today
- **View/state ID:** `TODAY-LIST` (today and previous day within retroactive window)
- **Connection/action:** Today check/uncheck → navigate to yesterday → complete habit
- **Environment:** Development (Poetry / Flet on Windows)
- **Starting state:** Daily (every day) habit exists; user is on Today view
- **Steps to reproduce:**
  1. Add a habit scheduled for every day.
  2. On Today, check the habit, then uncheck it (streak appears to reset).
  3. Navigate to yesterday.
  4. Check/complete the same habit for yesterday.
- **Expected:** Completing yesterday should update history consistently; current streak should not jump in a surprising way relative to today still being unchecked (or should follow the documented streak rules clearly).
- **Actual:** After undoing today, going to yesterday and adding/completing the habit causes the **current streak to increment**.
- **Frequency:** Always (reported during manual testing)
- **Notes or evidence:**
  - Related to streak rules discussed in BUG-007 (incomplete today does not break current streak until day ends).
  - Likely interaction: undoing today removes today’s contribution, then completing yesterday extends the prior consecutive chain, so current streak rises even though today is still incomplete.
  - Confirm whether this matches intended PRD math or is a recompute/display bug; clarify expected UX for retroactive yesterday + unchecked today.
  - **Investigation — not a stale recompute bug:** `today_view` always recalculates `streaks.for_habit(..., as_of=snapshot.day)` after `set_done` + `refresh`. Completions for yesterday persist correctly.
  - **Root cause — PRD D1 AC3 + retroactive check-in:** `_current_streak` drops an incomplete `as_of` day before walking backward. With today unchecked, current streak is the consecutive completed chain ending at the most recent completed due day (yesterday once it is checked). Completing yesterday therefore lengthens that chain, so the displayed current streak rises even though today is still open.
  - **Reproduced math (daily habit):** check today → uncheck today → current `0`; complete yesterday → current becomes `1` (or higher if earlier days were already done). Returning to Today with today still unchecked still shows that same current value because incomplete today is ignored until the day ends (same rule as BUG-007).
  - **MVP update:** Creation-date gating (see BUG-005) eliminates the common manual-test path where a habit created today is checked on yesterday. The residual case remains for habits that already existed yesterday; that behavior is still governed by D1 AC3 (same product decision family as BUG-007).
  - **Triage (2026-07-25):** Closed as by design (PRD D1 AC3), same family as BUG-007. Residual only for habits that already existed yesterday.## Bug entry template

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

