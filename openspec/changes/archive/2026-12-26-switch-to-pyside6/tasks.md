# Tasks

## 1. Dependencies

- [x] 1.1 In `pyproject.toml`: remove `kivy`, add `PySide6==6.12.1`, add `pytest-qt` to the `test` extra; reinstall with `.venv/bin/pip install -e .[test]`; verify `.venv/bin/python -c "import PySide6; print(PySide6.__version__)"` prints 6.12.1

## 2. Views: rewrite app.py on PySide6

- [x] 2.1 Rewrite `src/pinke/app.py`: `main()` with `QApplication`, `PinkeApp(QMainWindow)` with native `QMenuBar` (File/CBS/Help) and one `QToolBar` rebuilt per screen with that screen's QActions exactly once; four view widgets in a `QStackedWidget`; verify menu/toolbar structure with new tests in `tests/test_app.py` via `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_app.py`
- [x] 2.2 Replace the three GridLayout tables with `QTableWidget` (line items: CBS code, Description, Qty, Unit price, Total; CBS overview: Template, Kind; CBS entries: Code, Description, depth-indented code cells), wire whole-row selection to the existing selection handlers, move line-item Delete to the toolbar acting on the selected row; replace TextInput/Spinner with QLineEdit/QComboBox and Popup with QMessageBox; delete `src/pinke/theme.py`; keep all behavior (totals, CBS editor Add/Save/Up/Down/In/Out/Delete on selection, seed sync) via tests in `tests/test_app.py`

## 3. Tests and docs

- [x] 3.1 Rewrite `tests/test_app.py` on pytest-qt (offscreen, fresh temp DB per test) covering the same behavior as before plus the Qt structure (menu bar, toolbar once per screen, table headers/rows, selection-driven actions); update `AGENTS.md` (toolkit, layout, test command) and `.devcontainer` notes if Qt runtime libraries are needed

## 4. Integration check

- [x] 4.1 Run the full suite `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest` (with `env -u LD_LIBRARY_PATH` if the environment requires it) and confirm all tests pass

## Workflow follow-up

- After implementation and review, sync the delta specs into the main specs, validate (`openspec validate --specs`), archive the change (`openspec archive switch-to-pyside6 --yes`), and create one git commit referencing `switch-to-pyside6`.
