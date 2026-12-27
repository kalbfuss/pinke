# Tasks

## 1. Horizontal splitter and width persistence (src/pinke/app.py)

- [x] 1.1 `ProjectListScreen`: replace the HBox row with a horizontal `QSplitter` (stretch (1, 0), children not collapsible, handle width 6); panel gets `setMinimumWidth(240)` instead of the fixed 320.
- [x] 1.2 Width save/restore: `splitterMoved` persists `panel.width()` under `projectPanel/width`; a pending saved-or-default (320) width is applied once via a zero timer started by the panel's `shown` signal and the screen's `showEvent`, guarded by `panel.isVisible()`.
- [x] 1.3 `ProjectEditorPanel`: new `shown` signal emitted from `showEvent`; explicit handle width 6 on the vertical (description) splitter.

## 2. Tests

- [x] 2.1 New tests in `tests/test_app.py`: panel width persists across two MainWindow instances; panel opens at the 320 px default when never adjusted; dragging far left clamps at the 240 px minimum.
- [x] 2.2 Targeted tests, then exactly one full suite run (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest -q`).

## 3. Workflow

- [x] 3.1 Validate (`openspec validate --strict project-panel-width`), archive (ADDED-only delta: try `openspec archive -y` first), and make exactly one git commit at the end referencing the change name.
