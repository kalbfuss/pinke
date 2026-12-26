# Proposal

## Why

Kivy draws every widget itself, so the app never looks like a native desktop application: no native menu bar, native dialogs, or platform-styled buttons and tables — all chrome is custom-drawn. The user wants a natural, native desktop "look and feel". PySide6 (Qt for Python) provides exactly that: native widgets, a native menu bar, toolbars, tables, and dialogs on Windows, macOS, and Linux, while the app stays a single Python codebase.

## What Changes

- **Dependency swap**: remove `kivy` from `pyproject.toml`; add `PySide6==6.12.1` (latest PyPI release). Test extra gains `pytest-qt` (4.5.0) for headless Qt tests. `sqlalchemy`/`alembic` stay.
- **View layer rewrite** (`src/pinke/app.py`): `QApplication` + `QMainWindow` with a `QStackedWidget` holding the four views (project list, project detail, CBS overview, CBS entries). Native `QMenuBar` with File (New project, Quit), CBS (CBS templates), Help (About). A `QToolBar` whose `QAction`s are set per screen, each exactly once. The three tables become `QTableWidget` (line items: CBS code, Description, Qty, Unit price, Total; CBS overview: Template, Kind; CBS entries: Code, Description) with full-row selection; the line-item Delete acts on the selected row via the toolbar. Forms use `QLineEdit`/`QComboBox`; About and delete-confirmation use `QMessageBox`.
- **`src/pinke/theme.py` removed**: with a native Qt style there is no hand-rolled palette/chrome to maintain.
- **Unchanged**: `models.py`, `cbs.py`, `validation.py`, `storage.py`, `bkp_seed.py` — model, validation, storage, and the 917-entry BKP seed are toolkit-independent. Entry point `pinke = "pinke.app:main"` stays.
- **Tests**: `tests/test_app.py` rewritten on pytest-qt with `QT_QPA_PLATFORM=offscreen` (no display needed); AGENTS.md test command updated accordingly.
- **Platform scope**: desktop only — Windows, macOS, Linux. Android/iOS are dropped (Qt does not target them).
- **Devcontainer**: tests run offscreen; the app itself runs on the host X display `:77` via Qt's xcb platform (standard GL/X11 libraries).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: native desktop appearance via Qt; native menu bar and toolbar; supported platforms reduced to Windows, macOS, Linux.
- `line-item-estimation`: line items shown in a `QTableWidget`; Delete acts on the selected row via the toolbar.
- `cbs-template-management`: template and entry lists are `QTableWidget`s; the selected row is highlighted.
- `cbs-hierarchy`: entry rows left-aligned in the table, indented by depth; selected row highlighted.

## Impact

- `pyproject.toml`: drop `kivy`, add `PySide6==6.12.1`, test extra `pytest-qt`; `.venv` reinstalled.
- `src/pinke/app.py`: full rewrite on PySide6 (same screens, same behavior, same selection-based CBS editing, same method-level semantics).
- `src/pinke/theme.py`: deleted.
- `tests/test_app.py`: rewritten for Qt (offscreen); all behavior tests preserved.
- `AGENTS.md`: updated commands/layout notes (PySide6 instead of Kivy, offscreen test run).
- `.devcontainer/`: note Qt xcb runtime libraries if needed.
- `openspec/specs/`: delta specs for the four UI capabilities above.
- Assumptions: PySide6 6.12.1 manylinux wheel runs on the devcontainer's glibc; `QT_QPA_PLATFORM=offscreen` works for tests without X; 917 BKP rows are fine in a `QTableWidget` with sorting disabled; "native look and feel" means no custom theming — the platform style is used as-is; dropping Android/iOS is accepted (desktop-only scope).
