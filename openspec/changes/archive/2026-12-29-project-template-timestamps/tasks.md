# Tasks

## 1. Storage + models

- [x] 1.1 `storage.py`: `last_modified` on `projects`, `created_at`/`last_modified` on `cbs_templates` (nullable, Python-side UTC-ISO defaults); `_migrate` + startup `_backfill_timestamps()`
- [x] 1.2 `storage.py`: `_touch()` in update/move/create/clone for projects and templates and in all line-item/allocation and entry mutators; `_to_project`/`_to_template` parse to `datetime`
- [x] 1.3 `models.py`/`cbs.py`: `created_at`/`last_modified` fields on `Project` and `CbsTemplate`
- [x] 1.4 `tests/test_storage.py`: created set once, last-modified bumps on project/line-item and template/entry changes, clone gets fresh timestamps, migration backfill

## 2. Formatting + panels

- [x] 2.1 `i18n.py`: `format_timestamp()` using the active language's `QLocale` (local time, ShortFormat)
- [x] 2.2 `panels.py`: read-only "Created"/"Last modified" rows in `ProjectEditorPanel` and `CbsTemplateEditorPanel` (filled in show_*, re-labeled in retranslate)
- [x] 2.3 tests: panel shows locale-formatted timestamps (EN + DE), i18n coverage

## 3. Specs + i18n

- [x] 3.1 Merge deltas into sqlite-persistence, project-management, cbs-template-management, internationalization
- [x] 3.2 pybabel extract/update/compile with German msgstrs ("Created", "Last modified")

## 4. Tests + workflow

- [x] 4.1 Targeted modules, then exactly one full suite run
- [x] 4.2 validate, archive the change, single commit referencing `project-template-timestamps`
