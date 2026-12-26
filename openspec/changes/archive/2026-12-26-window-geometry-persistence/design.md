# Design: window-geometry-persistence

## Context

`MainWindow` in `src/pinke/app.py` currently sets no size (Qt default) and
saves nothing; `closeEvent` only closes the storage. `PinkeApp.run()` constructs
the window and calls `show()`. See proposal.md for motivation and the delta
spec for the required behavior.

## Goals / Non-Goals

**Goals:**
- Larger default size (1280x800) on first start.
- Window size and maximized state survive an application restart.

**Non-Goals:**
- No window-position persistence; the window manager chooses the position.
- No clamping of the window size or position, neither at startup nor during
  runtime.
- No per-monitor geometry memory, no persistence of which tab was active.
- Window state is not stored in the domain database.

## Decisions

### 1. QSettings for persistence, injectable for tests
Window state is saved with `QSettings("pinke", "pinke")` (per-user config
file, INI on Linux) under the keys `window/width`, `window/height`, and
`window/maximized`. `MainWindow` accepts an optional `settings` parameter
defaulting to that QSettings, so tests inject a temporary INI file and never
touch the real user config. Alternative considered: a table in the SQLite
database — rejected because window state is per-user application state, not
domain data, and QSettings handles the per-user config path natively.

### 2. Explicit size values plus a maximized flag
The size travels as two integer settings (`window/width`, `window/height`)
plus a `window/maximized` bool, restored explicitly via `resize` and
`setWindowState(... | Qt.WindowMaximized)` before `show()`. Saving uses
`normalGeometry()`, so a maximized window still saves the size it returns to
when unmaximized. Alternative considered:
`QWidget.saveGeometry()`/`restoreGeometry()` — rejected after implementation
showed an asymmetric frame-margin offset between saving (window shown) and
restoring (window not yet shown).

### 3. Larger default size 1280x800 without clamping
With no saved state (or an unreadable one), the window resizes to exactly
1280x800. A fixed default is predictable; the user explicitly requested no
screen-size clamp.

### 4. Window-manager-controlled position
No position settings, `move` calls, or move-event corrections are used. The
window manager chooses the window position on every start, and the window is
never moved or resized to enforce screen boundaries.

## Risks / Trade-offs

- [QSettings INI roundtrip yields strings for ints/bools] → small `_settings_int`
  and `_as_bool` helpers tolerate string values and fall back to defaults.
- [Offscreen test screen may be smaller than the default] → tests assert the
  exact default and restored sizes instead of deriving clamped expectations.
- [Restoring before the window is shown] → the requested size is applied to
  the widget before `show()`; the window manager remains responsible for the
  final placement.

## Migration Plan

No data migration. Existing users simply get the larger default on the first
start after the update; from then on their size and maximized state persist.
Roll back with `git revert` of the change commit.

## Open Questions

None.
