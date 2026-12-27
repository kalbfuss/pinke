# Tasks

## 1. Panel rework (src/pinke/app.py)

- [x] 1.1 `ProjectEditorPanel`: replace the description QLineEdit with a `QPlainTextEdit` (`description_edit`); wrap the upper form and the description pane in a vertical `QSplitter`; persist the description pane height on `splitterMoved` under `projectPanel/descriptionHeight` and restore it on the splitter's first Resize via an event filter.
- [x] 1.2 Replace the "Close" text button with a flat `QToolButton` ("×", tooltip `tr("Close")`) aligned to the panel's top-right corner; keep the `close_button` attribute and clicked-to-hide wiring.
- [x] 1.3 `ProjectListScreen`: place table and panel in a QHBoxLayout row (table stretch 1, panel fixed width 320); pass `window.settings` to the panel.

## 2. Tests

- [x] 2.1 Update the existing panel tests (`description_edit.setPlainText`/`toPlainText`, close-button tooltip assertion).
- [x] 2.2 New tests: panel right of the table, description height persisted across two MainWindow instances, close symbol in the top-right corner.
- [x] 2.3 Targeted tests, then exactly one full suite run (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest -q`).

## 3. Workflow

- [x] 3.1 Validate (`openspec validate --strict project-panel-beside-table`), merge the delta into the main `project-management` spec (agent-driven: MODIFIED replace, REMOVED delete, ADDED insert), archive with `--skip-specs`, and make exactly one git commit at the end referencing the change name.
