# Tasks

## 1. Project scaffolding and packaging

- [x] 1.1 Create `pyproject.toml` (setuptools backend, `kivy` dependency, console script `pinke = "pinke.app:main"`) and the `src/pinke/` package skeleton with `__init__.py`; verify with `pip install -e .` succeeding and `python -c "import pinke"` working.
- [x] 1.2 Update `README.md` with setup and run instructions (`pip install -e .`, `pinke` or `python -m pinke`); verify the documented commands run as written.

## 2. Data model and SQLite storage

- [x] 2.1 Implement `pinke/models.py` with `Project` and `LineItem` dataclasses and total computation (`sum(quantity * unit_price)`); verify with pytest cases for the spec scenarios: 2 × 50.00 + 3 × 10.50 = 131.50 and empty project = 0.00.
- [x] 2.2 Implement `pinke/storage.py`: SQLite schema (`projects`, `line_items` with FK), CRUD for projects and line items, `project_total`, and a `Storage(path)` constructor so tests can use a temp file; verify with pytest covering create/list/delete project, add/update/delete line item, and persistence across a close/reopen of the same database file.
- [x] 2.3 Add input validation helpers (non-empty name/description, quantity > 0, unit price >= 0) used by both UI and storage; verify with pytest for each invalid-input scenario in the specs.

## 3. Kivy application UI

- [x] 3.1 Implement `pinke/app.py`: Kivy `App` with `ScreenManager`, project-list screen with empty-state message, and app entry `main()`; database path taken from `App.user_data_dir`; verify with a headless smoke test that builds the app root widget without opening a window plus `python -m pinke` launching on desktop.
- [x] 3.2 Implement create-project flow with empty-name rejection and error message; verify the spec scenario via a widget-level test (empty name shows error, valid name adds project to list).
- [x] 3.3 Implement project-detail screen: line-item list, add/edit/delete line items with validation, and live total formatted to two decimals; verify widget builds headlessly and total label matches storage result for the spec's 131.50 scenario.
- [x] 3.4 Implement delete-project with confirmation dialog; verify confirming removes project and its line items, cancelling leaves them unchanged (storage-level pytest plus widget flow).

## 4. Integration and verification

- [x] 4.1 Run the full test suite (`pytest`) and the OpenSpec validation (`openspec validate --change "initial-kivy-app" --strict`); verify both pass.
- [x] 4.2 Run the app end to end on the desktop target: create a project, add line items, see the total, restart the app, confirm data persisted; verify each spec scenario for app-shell, project-management, line-item-estimation, and sqlite-persistence is observable.

## Workflow follow-up

- After implementation and review, run the apply workflow (`openspec-apply-change`), then archive the change (`openspec-archive-change`) to merge the delta specs into `openspec/specs/`.
