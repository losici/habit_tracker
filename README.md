# Habit Tracker

A desktop-first, offline habit tracker built with [Flet](https://flet.dev) (Flutter UI in pure Python) and SQLite. Create habits, check them off daily, track streaks, and review weekly stats — all stored locally on your machine.

See [`docs/`](docs/) for the product spec ([PRD.md](docs/PRD.md)), architecture ([architecture.md](docs/architecture.md)), and build plan ([tasks.md](docs/tasks.md)).

## Logo attribution

The lotus image used as the Habit Tracker logo is `imgs/Image_by_rawpixel.com_on_Magnific.jpg`, credited as “Image by rawpixel.com on Magnific.”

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

## Tests

Run the current automated unit and integration tests:

```bash
poetry run pytest
```

These tests exercise the services, repositories, and SQLite data layer without
opening the Flet interface.

Install Chromium once for the Playwright UI tests:

```bash
poetry run playwright install chromium
```

Then run the UI tests:

```bash
poetry run pytest ui_tests --browser chromium
```

They run headlessly against the Flet web interface and use a new temporary
SQLite database for every test. Add `--headed` to watch the browser:

```bash
poetry run pytest ui_tests --browser chromium --headed
```

## Project layout

```
src/
  main.py               # Flet entry point (thin)
  habit_tracker/        # application package (views, services, data layer)
tests/                  # fast service and data-layer tests
ui_tests/               # Playwright browser UI tests
docs/                   # PRD, architecture, task list
```
