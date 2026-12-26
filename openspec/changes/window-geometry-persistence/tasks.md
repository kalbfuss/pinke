# Tasks: window-geometry-persistence

## 1. Window state persistence

- [x] 1.1 Add window size and maximized-state persistence to `MainWindow` in `src/pinke/app.py`: injectable `QSettings` (default `QSettings("pinke", "pinke")`), larger default size (1280x800) when no saved state exists, save size + maximized state in `closeEvent`, and restore them on construction; do not save or restore the position and do not clamp size or position; verify with tests using a temporary QSettings: first start uses the exact larger default, a resized window is restored after close + recreate, and a maximized window opens maximized again

## 2. Integration

- [x] 2.1 Run the full test suite (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`) and fix any regressions; verify all tests pass
- [x] 2.2 Start the app (`env -u LD_LIBRARY_PATH .venv/bin/pinke`) and verify on the display: the window opens larger, a resized window is restored after close + relaunch, a maximized window reopens maximized; verify the app starts without errors

## Workflow follow-up

- Commit the implementation in one git commit referencing the change name (e.g. `feat: window-geometry-persistence ...`).
- Sync specs with `openspec-sync-specs` and archive with `openspec-archive-change` after implementation.
