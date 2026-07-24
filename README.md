# Habit Tracker

A desktop-first, offline habit tracker built with [Flet](https://flet.dev) (Flutter UI in pure Python) and SQLite. Create habits, check them off daily, track streaks, and review weekly stats — all stored locally on your machine.

See [`docs/`](docs/) for the product spec ([PRD.md](docs/PRD.md)), architecture ([architecture.md](docs/architecture.md)), and build plan ([tasks.md](docs/tasks.md)).

## Requirements

- Python 3.12 or 3.13
- [Poetry](https://python-poetry.org/docs/#installation) 2.x
- To build a standalone executable: the [Flutter SDK](https://docs.flutter.dev/get-started/install) (required by `flet build`)

## Install

```bash
poetry install
```

This creates a virtual environment and installs all dependencies from `pyproject.toml` / `poetry.lock`.

## Run (development)

```bash
poetry run flet run src/main.py
```

Opens the app in a native desktop window. Add `--web` to run it in the browser instead.

## Build (standalone Windows executable)

```bash
poetry run flet build windows
```

The packaged app is written to `build/windows/`. Use `flet build macos` or `flet build linux` on the respective OS. A build requires the Flutter SDK to be installed and on your `PATH`.

## Test

```bash
poetry run pytest
```

## Project layout

```
src/
  main.py               # Flet entry point (thin)
  habit_tracker/        # application package (views, services, data layer)
docs/                   # PRD, architecture, task list
```
