# Proposal: window-geometry-persistence

## Why

The window opens in Qt's small default size on every start, and any size the
user sets is lost when the application quits. Users want a larger window at
first start and their chosen size and maximized state back on the next start.

## What Changes

- First start (no saved state): the window opens with a larger default size
  (1280x800).
- On close, the window size and maximized state are saved (per-user
  QSettings); on the next start they are restored — a window that was
  maximized opens maximized again.
- The window position is not saved or restored. No size or position clamping
  is applied.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: new requirement for remembering the window size and maximized
  state across restarts (larger default, saved size and maximized state).

## Impact

- `src/pinke/app.py`: `MainWindow` restores the window size and maximized
  state on construction (injectable `QSettings`) and saves them in
  `closeEvent`; new default-size constants.
- `tests/test_app.py`: persistence and maximized-restore tests using a
  temporary `QSettings` file.
- No changes to `storage.py`, `models.py`, `validation.py`, `dialogs.py`, or
  the database schema; window state lives in a per-user QSettings file, not
  in the domain database.
