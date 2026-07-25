# Habit Tracker — UI View Catalog

This document describes the UI that is currently implemented. Use the view and
state IDs below when reporting bugs so that the affected interface is
unambiguous.

## Application frame

Authenticated views share this frame:

```text
+-----------------------------------------------------------+
|  Screen title                       [profile] [settings]   |
+---------+-------------------------------------------------+
| Today   |                                                 |
| Habits  |              Active view content                |
| Stats   |                                                 |
|         |                                                 |
+---------+-------------------------------------------------+
```

- The top app bar shows the active screen title, current profile, and a
  Settings button.
- The left navigation rail connects Today, Habits, and Stats.
- Login and Register use a standalone centered layout without this frame.
- Unauthenticated access to any protected route redirects to Login.

## Navigation map

```text
App launch
   |
   v
Login <-------- Logout / Delete profile
  |  \
  |   `------> Register
  |              |
  `--------------'
          |
          v
        Today <------> Habits <------> Stats
          |              |
          |              +--> Add/Edit habit dialog
          |              +--> Delete habit confirmation
          |
          +--> Habits (from an empty Today state)

Today / Habits / Stats ----> Settings
                                 |
                                 +--> Delete profile confirmation
```

Settings is opened from the app bar. After a Settings view is popped, the
router returns to Today.

## View catalog

### AUTH-LOGIN — Existing profile login

- **Route:** `/login`
- **Shown when:** At least one local profile exists.
- **Wireframe:**

```text
                  [check-circle icon]
                    Habit Tracker

             +--------------------------+
             | Welcome back             |
             | [Profile             v]  |
             | [Password          show] |
             | [inline error]           |
             | [       Log in        ]  |
             | Create another profile   |
             +--------------------------+
```

- **Connections:**
  - Successful login → `TODAY-LIST` or `TODAY-EMPTY`.
  - Create another local profile → `AUTH-REGISTER`.
  - Failed login → remains here and shows an inline error.

### AUTH-REGISTER — Create local profile

- **Route:** `/login` (alternate card)
- **Shown when:** No profile exists, or the user chooses to create another
  profile.
- **Wireframe:**

```text
                  [check-circle icon]
                    Habit Tracker

             +--------------------------+
             | Create a local profile   |
             | Habits stay on device    |
             | [Username              ] |
             | [Password          show] |
             | [Confirm password  show] |
             | [inline error]           |
             | [   Create profile    ]  |
             | Back to login            |
             +--------------------------+
```

- **Connections:**
  - Successful registration → `TODAY-EMPTY`.
  - Back to login → `AUTH-LOGIN` when another profile exists.
  - Validation failure → remains here and shows an inline error.

### TODAY-LIST — Daily checklist

- **Route:** `/today`
- **Shown when:** One or more habits are due on the selected day.
- **Wireframe:**

```text
 [<]  Saturday, July 25   [>] [Today]
      2 of 3 completed
 [============================-------]
 Check off each habit as you complete it.

 +-------------------------------------+
 | [x] Habit name      Current: 3 Best: 8 [fire] |
 +-------------------------------------+
 | [ ] Habit name      Current: 0 Best: 5 [fire] |
 +-------------------------------------+
```

- **Connections and actions:**
  - Previous/next arrows → another selected day in the same view.
  - Today → returns to the current date.
  - Habit checkbox → complete or undo, then refresh this view.
  - Navigation rail → Habits or Stats.
  - Settings button → Settings.
- **State rules:**
  - Future dates cannot be opened.
  - Days more than seven days in the past are read-only.

### TODAY-EMPTY — No habits due

- **Route:** `/today`
- **Shown when:** No habits are due on the selected day.
- **Wireframe:**

```text
 [<]  Saturday, July 25   [>] [Today]
      No habits scheduled

               [celebration icon]
              Nothing due today
                 Add a habit
```

- **Connections:**
  - Add a habit → `HABITS-LIST`; the user then opens the Add Habit dialog.
  - Date navigation behaves as in `TODAY-LIST`.
- **Past-day wording:** “Nothing was due this day.”

### TODAY-READONLY — Old daily checklist

- **Route:** `/today`
- **Shown when:** The selected day is outside the retroactive editing window.
- **Difference from `TODAY-LIST`:**
  - Checkboxes are disabled.
  - The helper text reads “This day is read-only.”

### HABITS-LIST — Manage habits

- **Route:** `/habits`
- **Shown when:** The profile has active habits.
- **Wireframe:**

```text
 Your habits                              [Add habit]
 Create routines and choose when they are due.

 +---------------------------------------------------+
 | [icon] Habit name · Every day  [up][down][edit][archive][delete] |
 +---------------------------------------------------+
 | [icon] Habit name · Mon · Wed  [up][down][edit][archive][delete] |
 +---------------------------------------------------+

 > Archived (2)
```

- **Connections and actions:**
  - Add habit → `DIALOG-HABIT-ADD`.
  - Edit → `DIALOG-HABIT-EDIT`.
  - Archive → refreshes this view and moves the habit to Archived.
  - Delete → `DIALOG-HABIT-DELETE`.
  - Up/down → reorders active habits and refreshes this view.
  - Expand Archived → shows archived habits.
  - Restore archived habit → returns it to the active list.

### HABITS-EMPTY — No active habits

- **Route:** `/habits`
- **Shown when:** The profile has no active habits.
- **Wireframe:**

```text
 Your habits                              [Add habit]

                    [add-task icon]
                 No active habits yet
          Create one to start your checklist.

 > Archived (0)
```

- **Connections:** Add habit → `DIALOG-HABIT-ADD`.

### STATS-WEEK — Weekly statistics

- **Route:** `/stats`
- **Shown when:** Viewing the current or a previous week.
- **Wireframe:**

```text
 [<] Jul 20 - Jul 26, 2026 [>]

 +----------------------+  +----------------------+
 | Overall completion   |  | Weekly trend         |
 | 75%                  |  | [trend icon]         |
 | 9 of 12 due habits   |  | Up 10 points         |
 +----------------------+  +----------------------+

 Seven-day view
 Habit             Mon Tue Wed Thu Fri Sat Sun
 Read               ✓   ✓   -   x   ✓   -   ✓

 Per habit
 Read                         5/6 (83%)
 [=================================-----]
```

- **Connections and actions:**
  - Previous/next arrows → another week in the same view.
  - Navigation rail → Today or Habits.
  - Settings button → Settings.
- **State rules:**
  - A future week cannot be opened.
  - Trend may be up, down, unchanged, or unavailable.

### STATS-EMPTY — Week without scheduled habits

- **Route:** `/stats`
- **Shown when:** No habits were scheduled in the selected week.
- **Difference from `STATS-WEEK`:**
  - The grid displays “No scheduled habits in this week.”
  - The per-habit section is empty.

### SETTINGS — Profile and local-data settings

- **Route:** `/settings`
- **Wireframe:**

```text
 Preferences
 +----------------------------------------------+
 | [Week starts on                         v]   |
 | [history] Retroactive check-ins              |
 |           Editable up to 7 days back         |
 +----------------------------------------------+

 Local data
 +----------------------------------------------+
 | Database location                            |
 | C:\...\habit_tracker.db                      |
 | All data is stored locally.                  |
 +----------------------------------------------+

 [Log out]                [Delete profile and data]
```

- **Connections and actions:**
  - Change week start → saves immediately and resets Stats to the current week.
  - Log out → `AUTH-LOGIN`.
  - Delete profile and data → `DIALOG-PROFILE-DELETE`.

## Dialog catalog

### DIALOG-HABIT-ADD — Add habit

- **Opened from:** `HABITS-LIST` or `HABITS-EMPTY`.
- **Fields:** Name, color hex, icon name, frequency.
- **Conditional field:** Selecting “Specific weekdays” reveals weekday
  checkboxes.
- **Actions:** Cancel closes the dialog; Save creates the habit and refreshes
  Habits; validation errors remain inline.

### DIALOG-HABIT-EDIT — Edit habit

- **Opened from:** An active habit row in `HABITS-LIST`.
- **Layout:** Same as Add Habit, prefilled with the selected habit.
- **Actions:** Cancel closes the dialog; Save updates the habit and refreshes
  Habits.

### DIALOG-HABIT-DELETE — Permanently delete habit

- **Opened from:** An active or archived habit row.
- **Warning:** Completion history will also be deleted.
- **Actions:** Cancel closes the dialog; Delete removes the habit and refreshes
  Habits.

### DIALOG-PROFILE-DELETE — Permanently delete profile

- **Opened from:** `SETTINGS`.
- **Warning:** All habits and completion history for the profile will be
  removed and cannot be recovered.
- **Actions:** Cancel closes the dialog; Delete removes the profile and returns
  to `AUTH-LOGIN` or `AUTH-REGISTER`.

## Planned but not implemented as a separate view

The product specification describes a Habit Detail screen with habit settings,
current and longest streaks, and history. The current application implements
habit creation and editing in dialogs instead; there is no `/habit/{id}` route.
Use the dialog IDs above when reporting current bugs.

## Referencing a UI bug

Include these fields in `docs/bugs.md`:

```text
View/state: HABITS-LIST
Connection/action: Edit button -> DIALOG-HABIT-EDIT
Starting state: One active daily habit
Expected: The dialog opens with the habit values prefilled
Actual: The weekday controls are visible for a daily habit
```

If the problem only occurs in a particular state, use the most specific ID,
such as `TODAY-READONLY` instead of only “Today.”
