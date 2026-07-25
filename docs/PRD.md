# Habit Tracker — Product Requirements Document (PRD)

A desktop-first habit tracker that lets a person build daily routines, check them off each day, keep their streaks alive, and see how their week went.

| Field | Value |
| --- | --- |
| Document type | Product Requirements Document (product-only) |
| Product | Habit Tracker |
| Platform | Desktop (Windows-first MVP), standalone app, no app store |
| Status | Draft v0.1 |
| Last updated | 2026-07-24 |
| Owner | Product owner |

---

## 1. Problem statement

People who want to build good habits struggle to stay consistent. Web and mobile habit apps exist, but they tend to be cloud-locked, ad-supported, subscription-driven, or so feature-heavy that the daily "did I do it?" loop gets buried. Many users also don't want their personal routine data sitting on someone else's server.

There is room for a **simple, private, offline desktop app** whose entire job is to make the daily check-in effortless and to give honest feedback (streaks and weekly stats) that keeps motivation high.

## 2. Product vision

A lightweight desktop application that a user opens once or twice a day to:

1. See the habits due today and check them off in seconds.
2. Feel rewarded by visible streaks.
3. Understand their consistency through a clear weekly view.

All data stays **on the user's machine**. No account server, no internet requirement, no subscriptions for the MVP. The experience should feel fast, calm, and encouraging rather than guilt-inducing.

## 3. Goals and non-goals

### 3.1 Goals (MVP)
- Let a user create a **local, password-protected account** and log in/out.
- Let a user **create, edit, and archive/delete habits** with a name, color/icon, and frequency (daily or specific weekdays).
- Let a user **mark a habit complete or undo it** for a given day from a fast "Today" view.
- **Compute and display streaks** (current and longest) with clear, predictable rules.
- Provide a **weekly statistics view** with per-habit and overall completion, a 7-day grid, and a simple trend vs. the previous week.
- Work **fully offline** as a standalone desktop app.

### 3.2 Non-goals (explicitly out of scope for MVP)
- Cloud sync or multi-device access.
- Social features (sharing, friends, leaderboards, accountability partners).
- Reminders, push notifications, or email.
- Mobile or web builds.
- Rich analytics beyond weekly stats (e.g. yearly heatmaps, correlations).
- Team/multi-user collaboration.

## 4. Success metrics

Because the MVP is offline and single-user, metrics are measured via **local, in-app instrumentation** (optionally surfaced to the user, never sent to a server).

| Metric | Definition | Target (early) |
| --- | --- | --- |
| Activation | User creates an account and at least 1 habit in first session | > 80% of new installs |
| Day-1 return | User opens the app again the day after install | > 50% |
| D7 retention | Active on at least one day in days 2-7 | > 35% |
| D30 retention | Active on at least one day in days 8-30 | > 20% |
| Habits per active user | Median number of active habits | 3-6 |
| Daily completion rate | Completed due-habits ÷ due-habits, per active day | > 60% |
| Time-to-check-in | Seconds from app open to first habit toggled | < 5s |

## 5. Personas

### 5.1 Primary: "The self-improver" (Sara, 29, knowledge worker)
Wants to build a few daily routines (exercise, reading, no-phone-before-bed). Works at a laptop most of the day, so a desktop app fits her workflow. Values privacy and dislikes subscription apps. Motivated by visible streaks but demotivated by apps that nag or shame her.

### 5.2 Secondary: "The focused maker" (Marco, 41, engineer)
Tracks a small set of high-value habits and wants clean data he trusts, fully local. Cares about the app being fast, keyboard-friendly, and not cluttered. Will inspect where his data lives.

---

## 6. User stories and acceptance criteria

Stories are grouped by epic. Format: **As a** [user] **I want** [capability] **so that** [value]. Each has acceptance criteria (AC).

### Epic A — Account (local)

**A1. Register a local account**
As a new user I want to create a local account with a username and password so that my habit data is private on this device.
- AC1: On first launch with no accounts, the app shows a Register screen.
- AC2: User provides a display name/username and a password (with confirmation).
- AC3: Password must meet a minimum length (>= 8 chars); mismatched confirmation blocks submission with an inline error.
- AC4: On success, the account is created locally and the user is taken to the Home/Today screen.
- AC5: The password is never stored in plaintext (stored only as a salted hash).

**A2. Log in**
As a returning user I want to log in so that only I can see my data.
- AC1: If one or more accounts exist, the app shows a Login screen on launch.
- AC2: Correct credentials open the Home/Today screen.
- AC3: Incorrect credentials show a non-specific error ("Invalid username or password") and do not reveal which field was wrong.
- AC4: After a configurable number of failed attempts (default 5), the app introduces a short delay before further attempts.

**A3. Log out**
As a user I want to log out so that my data is protected when I step away.
- AC1: A Log out action is available from Settings.
- AC2: Logging out returns to the Login screen and requires credentials to re-enter.

**A4. Multiple local profiles**
As a household sharing one computer I want more than one local profile so that each person tracks their own habits.
- AC1: The Login screen lets the user pick from existing profiles or create a new one.
- AC2: Each profile's habits and history are fully isolated.

### Epic B — Habits

**B1. Create a habit**
As a user I want to create a habit so that I can start tracking it.
- AC1: Create form captures: name (required), color and/or icon (optional, sensible default), and frequency.
- AC2: Frequency options: **Daily** or **Specific weekdays** (choose one or more of Mon-Sun).
- AC3: On save, the habit appears in the habit list and, if due today, in the Today view.
- AC4: Empty name is rejected with an inline error.

**B2. Edit a habit**
As a user I want to edit a habit so that I can refine it as my routine changes.
- AC1: User can change name, color/icon, and frequency.
- AC2: Editing frequency does not delete existing completion history (see rules in section 9).

**B3. Archive or delete a habit**
As a user I want to stop tracking a habit so that my list stays relevant.
- AC1: **Archive** hides the habit from Today and active lists but preserves its history and past stats.
- AC2: **Delete** permanently removes the habit and its history after an explicit confirmation dialog.
- AC3: Archived habits can be viewed and restored from a dedicated "Archived" area.

**B4. View habit list**
As a user I want to see all my active habits so that I understand what I'm tracking.
- AC1: List shows each habit's name, color/icon, frequency, and current streak.
- AC2: Habits can be reordered by the user; the order persists.

### Epic C — Daily completion

**C1. See today's habits**
As a user I want a Today view so that I immediately know what's due.
- AC1: Today view lists only habits **due today** based on their frequency.
- AC2: Each item shows completion state (done / not done) and current streak.
- AC3: A summary shows "X of Y completed today."

**C2. Mark complete / undo**
As a user I want to check off a habit (and undo mistakes) so that my record is accurate.
- AC1: Toggling an item marks it complete for the current day; toggling again undoes it.
- AC2: The action updates streaks and the daily summary immediately.
- AC3: Toggling is fast (single click/keypress) and requires no confirmation.

**C3. Retroactive check-in (limited)**
As a user I want to fix a missed check-in for a recent day so that my streak reflects reality.
- AC1: User can open a recent day (within a bounded window — see Open Questions) and toggle completion for a habit that was due that day.
- AC2: Days outside the allowed window are read-only.
- AC3: Retroactive changes recompute streaks and stats accordingly.
- AC4: A currently active habit can be completed on any day within the retroactive window when its frequency schedules it, including days before the habit was created.

### Epic D — Streaks

**D1. Current streak**
As a user I want to see my current streak so that I stay motivated.
- AC1: Current streak counts consecutive **due days** completed up to and including today (or the most recent due day).
- AC2: A due day that has passed uncompleted breaks the streak (resets to 0).
- AC3: A not-yet-completed **today** does not break the streak until the day ends.

**D2. Longest streak**
As a user I want to see my longest streak so that I can try to beat it.
- AC1: Longest streak is the maximum run of consecutive completed due days ever recorded for that habit.
- AC2: It never decreases due to future misses.

**D3. Streak rules clarity**
As a user I want streak rules to be predictable so that I trust the numbers.
- AC1: Only **due days** count toward a streak; non-due days (per frequency) are skipped, not counted as misses.
- AC2: The "day boundary" uses the device's local date; the rules are documented in-app (a short help tooltip).

### Epic E — Weekly statistics

**E1. Weekly overview**
As a user I want a weekly stats view so that I understand my consistency.
- AC1: Shows the current week (configurable start day, default Monday) as a 7-day grid.
- AC2: Displays overall completion % (completed due-habits ÷ due-habits for the week).
- AC3: Displays per-habit completion for the week.

**E2. Trend vs. previous week**
As a user I want to compare with last week so that I know if I'm improving.
- AC1: Shows this week's overall % alongside last week's, with an up/down/flat indicator.
- AC2: Handles a first week gracefully (no prior week → shows "no comparison yet").

**E3. Navigate weeks**
As a user I want to browse past weeks so that I can review history.
- AC1: User can page to previous weeks; future weeks are not navigable.
- AC2: Past weeks are read-only in the stats view.

---

## 7. Key user flows

### 7.1 Daily completion loop (primary flow)

```mermaid
flowchart TD
    Launch[Open app] --> HasAccount{Account exists?}
    HasAccount -->|No| Register[Register local account]
    HasAccount -->|Yes| Login[Log in]
    Register --> Today[Today view]
    Login --> Today
    Today --> DueCheck{Habits due today?}
    DueCheck -->|No| Done["Show 'nothing due today'"]
    DueCheck -->|Yes| Toggle[Toggle habit complete/undo]
    Toggle --> Recompute[Update streak and daily summary]
    Recompute --> More{More to check off?}
    More -->|Yes| Toggle
    More -->|No| Review["Optional: view Weekly Stats"]
    Review --> Close[Close app]
    Done --> Close
```

### 7.2 First-run flow
1. App launches with no accounts → Register screen.
2. User registers → lands on empty Today view with a prompt to create the first habit.
3. User creates 1-3 habits → they appear in Today (if due) and the habit list.

### 7.3 Create-habit flow
1. From Today or Habits, user selects "Add habit."
2. User enters name, picks color/icon, chooses frequency (Daily or specific weekdays).
3. Save → habit appears in the relevant lists; if due today, it shows in Today.

### 7.4 Review-week flow
1. User opens Weekly Stats.
2. Sees 7-day grid, overall %, per-habit breakdown, and trend vs. last week.
3. Optionally pages to a previous week (read-only).

## 8. Screen inventory (product-level)

| Screen | Purpose | Key elements |
| --- | --- | --- |
| Login / Register | Authenticate or create a local account | Profile picker, username, password, register/login actions |
| Home / Today | Daily check-in hub | Due-today list, complete/undo toggles, "X of Y done", quick add |
| Habits | Manage all habits | Active list, reorder, edit, archive/delete, archived area |
| Habit detail | View/edit one habit | Name, color/icon, frequency, current & longest streak, history |
| Weekly Stats | Consistency feedback | 7-day grid, overall %, per-habit %, trend vs last week, week navigation |
| Settings | App/account preferences | Log out, week start day, retroactive window info, data location, delete data |

## 9. Rules and edge cases

- **Missed day:** A due day that ends without completion counts as a miss and breaks the current streak. Non-due days are ignored (never a miss).
- **Editing frequency:** Changing a habit's frequency applies **going forward** from the edit date. Past completion records are preserved; historical streaks/stats are computed against the frequency that was in effect (MVP simplification: if per-day frequency history is not tracked, document that past days use the current frequency and note this limitation — see Open Questions).
- **Archive vs delete:** Archiving preserves history and past weekly stats; deleting removes the habit and its records after explicit confirmation.
- **Retroactive edits:** Allowed only within a bounded recent window; older days are read-only to keep streaks trustworthy. A currently active habit is eligible on scheduled days in this window regardless of its creation date, and those completions count toward streaks and stats.
- **Day boundary / timezone:** The current day is based on the device's local date. If the device timezone or clock changes, the app uses the local date at the moment of the action.
- **Empty states:** No habits → Today shows a friendly prompt to add one. No due habits today → "Nothing due today." First week → weekly trend shows "no comparison yet."
- **Deleting all data:** Settings offers an explicit, confirmed "delete my data" action for the current profile.

## 10. Out of scope (MVP) and future roadmap

### Out of scope (MVP)
- Cloud sync / multi-device.
- Reminders and notifications.
- Sharing / social / accountability features.
- Mobile and web builds.
- Advanced analytics (heatmaps, correlations, exports beyond basic).

### Future / v2 candidates
- Reminders and local notifications.
- Optional encrypted cloud backup and multi-device sync.
- Yearly heatmap and richer analytics.
- Data export/import (CSV/JSON).
- Mobile and web builds from the same codebase.
- Habit categories/tags and notes per check-in.
- Configurable goals (e.g. "5 times per week" flexible frequency).

## 11. Open questions
1. **Retroactive window length:** How many days back can a user edit a check-in? (Proposed default: 7 days.)
2. **Frequency-change history:** Do we need per-day frequency history so past stats stay exact after a frequency edit, or is the MVP simplification (past days use current frequency) acceptable for v1?
3. **Week start day:** Default Monday, user-configurable — confirm this is desired for the MVP.
4. **Password recovery:** Since accounts are local with no email, is there any recovery mechanism, or is a forgotten password a full data reset? (Proposed: no recovery in MVP; document clearly.)

---

## Appendix A — Recommended technical stack (informational)

The PRD is intentionally product-only; this appendix records the recommended stack so engineering can proceed. It is not binding on the product requirements above.

**Recommended: Flet.** Flet renders its UI with **Flutter** but lets you write the entire app in **pure Python** — a strong fit for a developer with C/C++/Python skills who is Flutter-curious but does not want to learn Dart. `flet build windows` produces a **standalone Windows executable** with an embedded Python runtime, satisfying the "desktop MVP, no app store" requirement. Flet ships Material-design widgets and built-in charts (useful for the weekly stats and streak visuals), and the same codebase can later target web/mobile if the roadmap calls for it. Local data can live in an on-device SQLite database.

**Main alternative: PySide6 (Qt for Python).** The most polished, production-proven desktop toolkit, pure Python, LGPL-licensed, with the richest native widget set. Trade-offs: steeper learning curve, non-Flutter UI, and larger bundles (~80-120 MB). Choose this if maximum native desktop fidelity matters more than a Flutter-based UI.

Other options considered (Flutter/Dart, Tkinter/CustomTkinter, Kivy, BeeWare) were set aside: Dart adds a new language with no MVP payoff, and the others are weaker on either polish or fit for this use case.
