# Habit Tracker — As-Built Wireframe Catalog

These PNG captures document the meaningful views and interaction states currently implemented in the application. They are high-fidelity, as-built references rather than low-fidelity design wireframes.

Generated on July 25, 2026 at a 1000 × 700 viewport.

Regenerate all images with:

```powershell
poetry run python ui_tests/capture_wireframes.py
```

## Authentication

### Auth Register

First-run registration form when no local profile exists.

![Auth Register](../imgs/wireframes/auth-register.png)

### Auth Register Error

Registration form with inline validation feedback.

![Auth Register Error](../imgs/wireframes/auth-register-error.png)

### Auth Login

Login form for an existing local profile.

![Auth Login](../imgs/wireframes/auth-login.png)

### Auth Login Error

Login form with inline validation feedback.

![Auth Login Error](../imgs/wireframes/auth-login-error.png)

### Auth Register Additional

Registration form opened when another profile already exists.

![Auth Register Additional](../imgs/wireframes/auth-register-additional.png)

## Today

### Today Empty

Today view when no habits are scheduled.

![Today Empty](../imgs/wireframes/today-empty.png)

### Today List

Daily checklist with due habits, completion, and streak states.

![Today List](../imgs/wireframes/today-list.png)

### Today Readonly

Checklist outside the seven-day retroactive editing window.

![Today Readonly](../imgs/wireframes/today-readonly.png)

## Habits

### Habits Empty

Habits view before the first habit is created.

![Habits Empty](../imgs/wireframes/habits-empty.png)

### Habits List

Active habits with schedule labels and management actions.

![Habits List](../imgs/wireframes/habits-list.png)

### Habits Archived Expanded

Habits view with the archived section expanded.

![Habits Archived Expanded](../imgs/wireframes/habits-archived-expanded.png)

## Habit dialogs

### Dialog Habit Add Daily

Add-habit dialog with the default daily frequency.

![Dialog Habit Add Daily](../imgs/wireframes/dialog-habit-add-daily.png)

### Dialog Habit Add Weekdays

Add-habit dialog with weekday selection visible.

![Dialog Habit Add Weekdays](../imgs/wireframes/dialog-habit-add-weekdays.png)

### Dialog Habit Add Error

Add-habit dialog with inline validation feedback.

![Dialog Habit Add Error](../imgs/wireframes/dialog-habit-add-error.png)

### Dialog Habit Edit

Edit-habit dialog populated with existing values.

![Dialog Habit Edit](../imgs/wireframes/dialog-habit-edit.png)

### Dialog Habit Delete

Permanent habit-deletion confirmation.

![Dialog Habit Delete](../imgs/wireframes/dialog-habit-delete.png)

## Statistics

### Stats Empty

Weekly statistics when no habits were scheduled.

![Stats Empty](../imgs/wireframes/stats-empty.png)

### Stats Week

Weekly completion summary, trend, grid, and per-habit progress.

![Stats Week](../imgs/wireframes/stats-week.png)

## Settings

### Settings

Profile preferences and local-data settings.

![Settings](../imgs/wireframes/settings.png)

### Dialog Profile Delete

Permanent profile-deletion confirmation.

![Dialog Profile Delete](../imgs/wireframes/dialog-profile-delete.png)
