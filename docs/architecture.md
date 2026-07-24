# Habit Tracker — Architecture Overview

A small architecture document for the MVP, focused on the **frontend (Flet) system architecture** and **layout structure**. It complements [PRD.md](PRD.md) (product) and [tasks.md](tasks.md) (build plan).

Stack: **Flet** (Flutter UI rendered from pure Python) + **SQLite** (built-in `sqlite3`), packaged as a standalone Windows desktop app via `flet build windows`.

---

## 1. High-level layers

The app is organized into clear layers so the UI never talks to the database directly. This keeps the storage backend swappable and the streak/stats logic unit-testable in isolation.

```mermaid
flowchart TD
    subgraph ui [Presentation - Flet]
        Entry["main.py - ft.app entry, theme, routing"]
        Views["Views - one per screen/route"]
        Components["Reusable components - habit tile, stat card, dialogs"]
    end
    subgraph state [Application state]
        Session["Session - current profile, week-start pref"]
        Router["Route handler - builds View stack"]
    end
    subgraph domain [Domain / services]
        HabitSvc["Habit service"]
        StreakSvc["Streak engine"]
        StatsSvc["Weekly stats service"]
        AuthSvc["Auth service - hashing, login"]
    end
    subgraph data [Data layer]
        Repos["Repositories / DAO"]
        DB["SQLite file - sqlite3"]
    end
    subgraph models [Models]
        Dataclasses["Dataclasses - Profile, Habit, Completion"]
    end

    Entry --> Router
    Router --> Views
    Views --> Components
    Views --> Session
    Views --> HabitSvc
    Views --> StreakSvc
    Views --> StatsSvc
    Views --> AuthSvc
    HabitSvc --> Repos
    StreakSvc --> Repos
    StatsSvc --> Repos
    AuthSvc --> Repos
    Repos --> DB
    Repos --> Dataclasses
    HabitSvc --> Dataclasses
```

- **Presentation (Flet):** builds the UI, handles user input, and reacts to state. No SQL, no business rules here.
- **Application state:** holds the current session (logged-in profile, preferences) and drives routing.
- **Domain / services:** pure Python logic (streaks, stats, auth, habit rules). No Flet imports — so it is testable without a UI.
- **Data layer:** repositories wrap `sqlite3`; the only place that knows SQL. Returns model objects, not raw rows.
- **Models:** plain `@dataclass` objects passed between layers.

### Golden rule
UI → services → repositories → SQLite. A layer only calls the layer directly beneath it. Services and repositories never import Flet.

---

## 2. Proposed source structure

```
habit_tracker/
  pyproject.toml            # project + [tool.flet] build config
  README.md
  src/
    habit_tracker/
      main.py               # ft.app entry, page/theme setup, router wiring
      app_state.py          # Session/AppState (current profile, prefs)
      router.py             # route -> View builder, View stack management
      theme.py              # colors, typography, light/dark theme
      models/
        __init__.py         # Profile, Habit, Completion dataclasses + enums
      data/
        db.py               # connection, schema init/migrations
        repositories.py     # ProfileRepo, HabitRepo, CompletionRepo
      services/
        auth_service.py     # register/login/logout, password hashing
        habit_service.py    # CRUD, due-today logic
        streak_service.py   # current/longest streak computation
        stats_service.py    # weekly aggregation, trend
      views/
        login_view.py
        today_view.py
        habits_view.py
        habit_detail_view.py
        stats_view.py
        settings_view.py
      components/
        habit_tile.py       # a single habit row with toggle + streak
        stat_card.py        # a metric card for the stats screen
        week_grid.py        # 7-day completion grid
        dialogs.py          # confirm dialog, habit edit form
  tests/
    test_streak_service.py
    test_stats_service.py
    test_repositories.py
```

This mirrors the task list: `data/` = task 2, `services/auth` = task 3, `services/habit` + views = tasks 4-5, `streak_service` = task 6, `stats_service` + `stats_view` = task 7.

---

## 3. Frontend system architecture (Flet)

### 3.1 Entry point and app object
`main.py` calls `ft.app(target=main)`. The `main(page: ft.Page)` function:
- Sets window title, min size, and applies `theme.py` (Material theme, light/dark).
- Creates the `AppState`/`Session` and the router.
- Registers `page.on_route_change` and `page.on_view_pop`, then navigates to the initial route.

### 3.2 Routing model
Flet uses a **stack of `ft.View` objects** (`page.views`). Each route (`/login`, `/today`, `/habits`, `/habit/{id}`, `/stats`, `/settings`) maps to a builder function that returns a `View`.

```mermaid
flowchart LR
    Start([App launch]) --> AuthCheck{Profiles exist and logged in?}
    AuthCheck -->|No| Login["/login"]
    AuthCheck -->|Yes| Today["/today"]
    Login -->|success| Today
    Today <--> Habits["/habits"]
    Habits <--> Detail["/habit/{id}"]
    Today <--> Stats["/stats"]
    Today <--> Settings["/settings"]
```

- Auth is enforced at the router: routes other than `/login` redirect back to `/login` if there is no active session.
- Navigation between primary screens (Today, Habits, Stats, Settings) uses a persistent **navigation rail** (see layout below); detail/edit screens are pushed onto the view stack and popped with back.

### 3.3 State management
Deliberately lightweight for an MVP — no external state library:
- **`AppState`/`Session`**: a single object holding the current profile and preferences (e.g. week-start day). Passed into views by the router.
- **Local view state**: each view holds references to its controls and calls `control.update()` (or `page.update()`) after a change. Example: toggling a habit tile updates that tile and the "X of Y done" header.
- **Data flow on an action** (e.g. check off a habit):
  1. Tile `on_click` calls `habit_service.toggle_completion(habit_id, date)`.
  2. Service writes via `CompletionRepo` and asks `streak_service` to recompute.
  3. View updates the tile's checked state, streak label, and the daily summary, then calls `update()`.

### 3.4 Separation from logic
Views import **services**, never repositories or `sqlite3`. Services and repositories never import `flet`. This is what allows tasks 6-7 (streaks, stats) to be covered by unit tests (task 10) without launching the UI.

---

## 4. Layout structure

### 4.1 Global shell (after login)
A consistent frame wraps the primary screens:

```
+-----------------------------------------------------------+
|  AppBar: "Habit Tracker"          [profile]  [settings]   |
+---------+-------------------------------------------------+
|         |                                                 |
|  Nav    |   Content area (active view)                    |
|  rail   |                                                 |
|         |   - Today / Habits / Stats                      |
|  Today  |                                                 |
|  Habits |                                                 |
|  Stats  |                                                 |
|         |                                                 |
+---------+-------------------------------------------------+
```

- **AppBar** (top): app title + quick access to profile/settings.
- **NavigationRail** (left): switches between the three primary destinations — Today, Habits, Stats.
- **Content area**: the active view. Uses a responsive column with a max content width so it looks good when the window is wide.
- **Login/Register** is a standalone centered layout **without** the rail (no session yet).

### 4.2 Per-screen layout sketches

- **Login / Register:** centered card — profile picker (or "new profile"), username, password, primary action button, inline error text.
- **Today:** header row ("Today, date" + "X of Y done"), then a scrollable `ListView` of `habit_tile` components (checkbox/toggle, name, color dot, current streak), and a floating "＋ Add habit" action.
- **Habits:** scrollable list of habits with reorder handles; each row has edit / archive / delete actions; a separate "Archived" section/expander; "＋ Add habit".
- **Habit detail / edit:** form (name, color/icon, frequency selector = Daily or weekday chips), plus current & longest streak and a compact history strip.
- **Weekly Stats:** `stat_card`s (overall % this week, trend vs last week), a `week_grid` (7 columns x habits), per-habit completion bars, and week back/forward navigation.
- **Settings:** list of items — logout, week start day, retroactive-window info, data file location, and a destructive "Delete my data" (confirmation dialog).

### 4.3 Reusable components
- `habit_tile` — one habit row; used by Today (with toggle) and Habits (with manage actions), configured via props.
- `stat_card` — a labeled metric with value and optional trend indicator.
- `week_grid` — the 7-day completion matrix.
- `dialogs` — confirm dialog and the habit add/edit form (shared by create and edit).

### 4.4 Theming & responsiveness
- Central `theme.py` defines color seed, typography, and light/dark variants; Material 3 via Flet.
- Layout uses `ft.ResponsiveRow`/expand and a capped content width so the window can be resized without breaking.
- Toggles and primary actions are keyboard-reachable (PRD target: check-in in under 5 seconds).

---

## 5. Data layer (summary, frontend-relevant)

Detailed schema is a build-time artifact (task 2); here's what the frontend relies on:
- One SQLite file in the OS user-data directory; all profiles inside, isolated by `profile_id`.
- Tables: `profiles`, `habits`, `completions`, with `UNIQUE(habit_id, date)` and foreign keys (deleting a habit cascades its completions).
- Repositories expose intent-revealing methods (e.g. `CompletionRepo.set_done(habit_id, date, done)`, `HabitRepo.list_active(profile_id)`), returning model objects the views can render directly.

---

## 6. Decisions and constraints
- **No external state-management or ORM** for the MVP — Flet's built-in control updates + a thin repository layer are enough and keep the dependency surface small.
- **Services are Flet-free** to preserve testability and a future path to web/mobile from the same logic.
- **Offline, single-file storage** aligns with the PRD privacy goal (all data local).
- **Windows-first packaging** via `flet build windows`; the same code can later target other desktop OSes / web without architectural change.
