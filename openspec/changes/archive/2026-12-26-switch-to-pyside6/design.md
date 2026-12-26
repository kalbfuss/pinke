# Design

## Context

`pinke` is a Python/Kivy app following MVC: models in `src/pinke/models.py` + `src/pinke/cbs.py`, shared rules in `src/pinke/validation.py`, controller in `src/pinke/storage.py` (SQLAlchemy/SQLite), views in `src/pinke/app.py` with hand-rolled chrome helpers in `src/pinke/theme.py`. Kivy draws all widgets itself, so the app has no native desktop look and feel (custom buttons, tables, dropdowns). This change replaces the Kivy view layer with PySide6 (Qt), keeping the model/validation/storage layers untouched. The `kivymd` branch explored KivyMD; this change deliberately goes native-desktop instead. Current behavior to preserve: four views (project list, project detail, CBS overview, CBS entries), selection-based CBS editing (select row, toolbar acts on selection, detail form below the list), BKP seed sync, hierarchy with position/parent, project and line-item logic.

## Goals / Non-Goals

**Goals:**
- Native desktop look and feel on Windows, macOS, Linux via Qt: native menu bar, toolbar, buttons, tables, input fields, and dialogs — no custom-drawn chrome.
- Same screens, behavior, and data as now; models/validation/storage/BKP seed unchanged.
- Each action button exactly once per screen and acting on the selected row.
- Headless tests via pytest-qt with the offscreen platform.

**Non-Goals:**
- Android/iOS support (dropped — Qt does not target them).
- Custom theming or dark mode — the platform's native style is used as-is.
- Changes to storage schema, validation, models, or the BKP seed.
- Drag-and-drop reordering (Up/Down buttons remain).

## Decisions

- **Dependency: `PySide6==6.12.1`** (latest PyPI), replacing `kivy`; test extra `pytest-qt` (4.5.0). sqlalchemy/alembic unchanged.
- **App structure.** `main()` creates a `QApplication` and a `PinkeApp(QMainWindow)`; a `QStackedWidget` holds the four view widgets (list, detail, cbs, cbs_entries). Navigation switches the stack index — same semantics as the ScreenManager.
- **Menu bar.** Native `QMenuBar` on the main window: File → New project, Quit; CBS → CBS templates; Help → About. Quit calls `QApplication.quit()`; About uses `QMessageBox.about`.
- **Toolbar.** One `QToolBar` on the main window; on every screen switch its actions are cleared and rebuilt with that screen's QActions exactly once (list: Add project, CBS templates; detail: Back, Add item, Delete; cbs: New, Rename, Open, Delete; cbs_entries: Back, Add, Save, Up, Down, In, Out, Delete).
- **Tables.** All three tables are `QTableWidget` with `setHorizontalHeaderLabels`, `setSelectionBehavior(SelectRows)`, `setSelectionMode(SingleSelection)`, sorting disabled. CBS entries table carries the 917 BKP rows — fine for QTableWidget with sorting off. Row selection is observed via `itemSelectionChanged` and mapped through a parallel id list (`self._row_ids`) to the selected model object; the selected row is highlighted natively by Qt. Line-item Delete is a toolbar action on the selected row (QTableWidget has no per-row buttons).
- **Indentation.** CBS entry code cells are left-aligned and prefixed with a per-depth indent (spaces), top-level at the left edge — same display contract as the current spec.
- **Forms.** `QLineEdit` for text inputs, `QComboBox` for the template/code/parent pickers (replaces Spinner; the code picker shows depth-indented labels). Error messages go to a red `QLabel` status line under the form, as now.
- **Dialogs.** Project deletion confirmation via `QMessageBox.question` (Yes/Cancel); About via `QMessageBox.about`.
- **theme.py deleted.** Native style replaces the palette; `entry_label`, `DB_FILENAME`, and `main` stay in `app.py`. Entry point `pinke = "pinke.app:main"` unchanged.
- **MVC mapping.** `models.py`/`cbs.py`/`validation.py`/`storage.py`/`bkp_seed.py`: unchanged (model/controller). `app.py`: pure Qt views. `tests/test_app.py`: pytest-qt view tests.
- **Tests.** `QT_QPA_PLATFORM=offscreen` + pytest-qt's `qapp`/`qtbot`; test command becomes `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest` (keep `env -u LD_LIBRARY_PATH` prefix only if the environment still needs it — verify at implementation; Qt offscreen does not use Mesa GL). Tests assert: native menu bar actions, toolbar actions once per screen, table headers/rows, row selection driving the toolbar actions, totals, CBS editor behavior.
- **Devcontainer.** App runs on host X `:77` via Qt xcb (needs standard GL/X11 libs in the container — verify and add to `.devcontainer` if missing). Tests need no display (offscreen).

## Risks / Trade-offs

- [Risk] PySide6 wheel system-library needs in the devcontainer (xcb/GL for running the app on :77; offscreen tests avoid this) → Mitigation: run tests offscreen; add missing apt packages to `.devcontainer` at implementation if the app fails to start.
- [Risk] QTableWidget with 917 rows could be slow to rebuild on every refresh → Mitigation: sorting disabled, `setUpdatesEnabled(False)` around rebuilds; acceptable at this scale.
- [Risk] pytest-qt introduces a QApplication singleton — tests must share one app (module-scoped fixture) and use a fresh temp DB per test → Mitigation: fixture creates `PinkeApp(db_path=tmp)` per test and closes storage afterwards.
- [Risk] Losing Android/iOS is a real scope reduction → accepted by the user (desktop-only request); recorded in the app-shell delta spec.

## Migration Plan

- No data migration: SQLite schema, seed, and all stored data are toolkit-independent.
- Dependency rollout: edit `pyproject.toml` (remove `kivy`, add `PySide6==6.12.1`, test extra `pytest-qt`), reinstall `.venv` (`pip install -e .[test]`).
- Rollback: restore `kivy` dependency and the previous `app.py`/`theme.py` from git (`0362252` on this branch) — no database impact.

## Open Questions

None blocking. Deferrable: exact Qt style per platform (native default; could force `fusion` for consistency — decided at implementation, default native), and whether the project list also becomes a table (currently a button list — kept as a list widget, only the three spec'd tables change).
