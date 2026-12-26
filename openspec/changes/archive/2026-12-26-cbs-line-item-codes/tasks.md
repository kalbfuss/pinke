# Tasks

## 1. Dependency and storage layer on SQLAlchemy

- [x] 1.1 Add `sqlalchemy>=2` to `dependencies` in `pyproject.toml` and verify `env -u LD_LIBRARY_PATH .venv/bin/pip install -e .[test]` succeeds
- [x] 1.2 Rewrite `src/pinke/storage.py` on SQLAlchemy: define the ORM `Base` and row mappings for `projects` and `line_items`, reimplement the existing `Storage` CRUD on an engine/session without raw SQL, and keep the public method signatures unchanged; verify the existing suite `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py` passes unmodified

## 2. Model layer: CBS dataclasses, seed data, extended models

- [x] 2.1 Create `src/pinke/cbs.py` with `CbsTemplate` and `CbsEntry` dataclasses, the `SIA_BKP_ENTRIES` seed (top-level BKP groups 0-9 with English labels), and `DEFAULT_TEMPLATE_NAME`; verify with new tests in `tests/test_cbs.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_cbs.py`
- [x] 2.2 Extend `Project` with `cbs_template_id` and `LineItem` with `cbs_code: str = ""` in `src/pinke/models.py`; verify `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_models.py` passes

## 3. Shared validation

- [x] 3.1 Add to `src/pinke/validation.py`: `require_template_name` (non-empty), `require_entry_code` (non-empty), and `require_cbs_code(code, template)` (non-empty and among the template's entry codes); verify `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_validation.py` passes with new cases

## 4. Storage: CBS schema, seeding, migration (via SQLAlchemy)

- [x] 4.1 Add ORM mappings for `cbs_templates(id, name UNIQUE, is_builtin)` and `cbs_entries(id, template_id REFERENCES cbs_templates ON DELETE CASCADE, code, description, UNIQUE(template_id, code))` plus the new `projects.cbs_template_id` and `line_items.cbs_code` columns; verify fresh-database creation via `tests/test_storage.py`
- [x] 4.2 Implement seeding of the built-in SIA BKP template on `Storage.__init__` when no built-in template exists, and the additive migration for older databases (detect missing columns via `sqlalchemy.inspect`, add them via SQLAlchemy DDL, point existing projects at the built-in template, set existing line items' `cbs_code` to `''`); verify with a migration test in `tests/test_storage.py` that builds an old-schema database, opens it with the new `Storage`, and checks data is preserved and the built-in template exists

## 5. Storage: CRUD for templates, entries, and coded line items

- [x] 5.1 Implement template CRUD (`create_template`, `list_templates`, `rename_template`, `delete_template` with re-pointing of projects to the built-in template and built-in protection) and entry CRUD (`add_entry`, `update_entry`, `delete_entry`, `entries_for_template`); verify `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py` passes, including duplicate-code rejection and free deletion of in-use entries
- [x] 5.2 Update `create_project` to accept and persist `cbs_template_id`, and `add_line_item`/`update_line_item`/`line_items_for_project` to read, validate via `require_cbs_code`, and persist `cbs_code`; verify `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py` passes, including acceptance of duplicate codes across line items

## 6. Views: Kivy UI

- [x] 6.1 Add `CbsManagerScreen` to `src/pinke/app.py`: template list with create/rename/delete and an entry editor (code + description fields, add/edit/remove entries); verify with `tests/test_app.py`
- [x] 6.2 Add a template spinner to the project-creation form in `ProjectListScreen` and pass the selection to `create_project`; verify with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`
- [x] 6.3 In `ProjectDetailScreen`, show the project's template name, add a code spinner fed from that template's entries (displaying "code — description") to the add-item form, and display the CBS code on each line-item row; verify with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`

## 7. Integration check

- [x] 7.1 Run the full suite `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass, including the new CBS tests

## Workflow follow-up

- After implementation and review, sync the delta specs into the main specs (`openspec sync specs`) and archive the change (`openspec archive change cbs-line-item-codes`). Note: the main specs under `openspec/specs/` are still empty because `initial-kivy-app` was never synced/archived — do that first so the MODIFIED deltas can be archived.
