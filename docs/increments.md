# Habit Tracker — Next Increments

Small post-MVP improvements. The current implementation priority is:

1. **INC-007** — adopt the lotus image as the app logo
2. **INC-008** — submit Login with Enter
3. **INC-001** — add the emoji picker
4. **INC-002** — add color swatches

The remaining increments are not yet prioritized.

| ID | Increment | Notes |
| --- | --- | --- |
| INC-007 | **Use the lotus image as the app logo** | Adopt `imgs/Image_by_rawpixel.com_on_Magnific.jpg` as the product logo throughout the app, beginning with Login/Register and the packaged application icon where supported. |
| INC-008 | **Enter submits Login** | On the Login screen, pressing Enter on the keyboard is equivalent to pressing the Login button: correct password enters the app; wrong password shows the usual inline error. |
| INC-001 | **Emoji picker on Add/Edit habit** | Replace the free-text icon name with a curated grid of typical habit emojis (e.g. 💧 🏃 📚 🧘 🥗 💤). User taps one; same choice available when editing. Show the emoji on Today, Habits, and Stats lists. |
| INC-002 | Color swatches on Add/Edit habit | Replace the hex text field with a small set of preset colors (and keep hex as optional advanced input if needed). |
| INC-003 | Clearer “create profile” from Welcome Back | Make “Create another local profile” more obvious so new household users are not stuck picking only existing names (see BUG-002). |
| INC-004 | Streak flame “at risk” state | While today is still unchecked, show a distinct flame style so it is clear the streak is alive but not yet secured (see BUG-007 product options). |
| INC-005 | Basic data export | Export habits + completions as CSV/JSON from Settings for backup and curiosity. |
| INC-006 | **Habit validity window** | When adding/editing a habit, choose *from when* and *until when* it counts. Replaces the implicit “always from creation” rule. |

## INC-001 detail (emoji picker)

- **Where:** `DIALOG-HABIT-ADD` and `DIALOG-HABIT-EDIT`
- **UX:** Name + emoji grid + color + frequency. Default emoji if none chosen.
- **Curated set (suggested):** ~12–20 common habit emojis; no free-text emoji required for v1 of this increment.
- **Display:** Use the stored emoji as the habit’s leading mark everywhere the Material icon is used today.

## INC-006 detail (habit validity)

Today a habit is due whenever its frequency matches and it is not archived. There is no explicit start/end the user controls. Validity answers: *on which calendar days should this habit appear and count?*

### What the user chooses on Add/Edit

| Field | Meaning | Default |
| --- | --- | --- |
| **Starts on** | First day the habit can appear (Today, past days in the window, Stats, streaks) | Today |
| **Ends on** | Last day it can appear; after that it is **ended** (not auto-archived) | No end (open-ended) |

Frequency (daily / weekdays) still decides *which* days inside that window are due. Archive/delete stay as separate actions.

### Answers to the product questions

| Question | Decision |
| --- | --- |
| See it in the past? | Deferred for post-MVP. MVP keeps creation-date gating (habits only from creation forward). If this increment ships later, **Starts on** must not imply pre-creation check-in unless PRD C3 is deliberately reopened; any earlier start stays within the **7-day** retroactive window. |
| See it in the next days? | Yes, while today ≤ **Ends on** (or there is no end). Future calendar days stay non-navigable for check-in; the habit remains due when those days arrive. |
| Always, or until a date? | Both: open-ended (“no end date”) or a concrete **Ends on**. |
| Can the duration be expanded? | Yes on Edit: move **Starts on** earlier (still not before today − 7), clear or push **Ends on** later. |

### Due-day rule

A habit is due on day `D` only if:

1. not archived,
2. not ended (`ends_on` is null or `D ≤ ends_on`),
3. `starts_on ≤ D`,
4. frequency schedules `D`.

Streaks and weekly stats use the same window so % and flames match what the user expects.

### Locked rules

1. **Starts on** cannot be earlier than today − 7 days (same bound as retroactive check-in).
2. After **Ends on**, the habit stays **ended** (inactive for new due days). The user may **extend** the end date (or clear it) to resume, or **archive** it deliberately. No auto-archive.
3. Shortening or shifting the window over days that already have check-ins **keeps history**; existing completions are never deleted by a validity edit.

## INC-007 detail (lotus app logo)

- **Asset:** `imgs/Image_by_rawpixel.com_on_Magnific.jpg`
- **Role:** This lotus image is the app's official logo, not a generic decorative image.
- **Initial placement:** Login/Register header, replacing the current generic check-circle icon.
- **App identity:** Use it for the packaged application icon and other product-branding surfaces where the platform and image format support it.
- **Presentation:** Preserve the aspect ratio, avoid stretching, and size it responsively without dominating the forms.
- **Packaging:** Include the image in development and packaged Windows builds.
- **Accessibility:** Label it “Habit Tracker logo” when informative, or mark it decorative where adjacent text already identifies the app.
- **Licensing:** Keep the Rawpixel/Magnific attribution in the project README. Confirm that the applicable source license permits logo use before distribution.

## INC-008 detail (Enter submits Login)

- **Where:** `AUTH-LOGIN` (Welcome Back / login form)
- **UX:** Pressing Enter while focus is on the password field (or the login form) runs the same action as the Login button.
- **Success:** Valid profile + password → authenticate and enter the app (same as clicking Login).
- **Failure:** Invalid password or other auth failure → stay on Login and show the usual inline error (same as clicking Login).
- **Scope:** Login only for this increment; Register Enter-to-submit can follow later if useful.
