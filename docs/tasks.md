# Habit Tracker — Build Task List

Build tasks for the MVP (Flet + Python), derived from [PRD.md](PRD.md). Tasks are dependency-ordered: scaffold, then data, then auth, then features, then polish/packaging.

## Assumed defaults (from PRD open questions)

- Retroactive check-in window: 7 days.
- Frequency-change history: past days are evaluated against the habit's current frequency (MVP simplification).
- Week start day: Monday (user-configurable in Settings).
- Forgotten password: no recovery in MVP (documented in-app).

## Tasks

- [x] 1. Scaffold Flet project
  - Poetry-managed `pyproject.toml` (Poetry 2.x, PEP 621 `[project]` table) plus Flet's `[tool.flet]` / `[tool.flet.app]` config in the same file; `src` layout, `main.py` entry, `.gitignore`, README, pinned dependencies (incl. `flet`), `requires-python` in a Flet-supported range.

- [x] 2. Local data layer
  - Storage schema for profiles, habits, and completions; init/migrations; repository/DAO functions.

- [x] 3. Local accounts (PRD Epic A)
  - Register, login, logout, multi-profile picker, salted password hashing, failed-attempt delay.

- [x] 4. Habit management (PRD Epic B)
  - Create / edit / archive / delete / list; name, color/icon, frequency (daily or specific weekdays); reordering.

- [x] 5. Today view (PRD Epic C)
  - Due-today filtering, complete/undo toggle, "X of Y done" summary, retroactive check-in within the window.

- [x] 6. Streak engine (PRD Epic D)
  - Current and longest streak over due days, day-boundary rules, recompute on toggle.

- [x] 7. Weekly Stats view (PRD Epic E)
  - 7-day grid, overall and per-habit completion %, trend vs previous week, week navigation.

- [x] 8. Settings
  - Logout, week start day, retroactive-window info, data location, delete-my-data with confirmation.

- [x] 9. Navigation and UI polish
  - Routing between screens, consistent Material theme, empty states, keyboard-friendly toggles.

- [ ] 10. Tests
  - Unit tests for streak logic, weekly stats aggregation, and data-layer functions.

- [ ] 11. Packaging
  - Configure and verify `flet build windows` for a standalone executable; document run/build steps in README.
