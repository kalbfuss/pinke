# Tasks

## 1. Rename the property to "Description" in the detail view and model docs

- [x] 1.1 `panels.py`: `description_label`/`description_input`, label `tr("Description")`, docstring.
- [x] 1.2 `project_detail.py`: focus call follows the rename.
- [x] 1.3 `models.py`: `LineItem` docstring documents `description`.
- [x] 1.4 i18n: drop the obsolete "Details" msgid (pybabel update + obsolete cleanup + compile).

## 2. Tests

- [x] 2.1 Rename usages in `test_project_detail.py`, `test_exchange_rates.py`; fix the German label expectation to "Beschreibung"; comment in `test_storage.py`.
- [x] 2.2 Run touched modules, then the full suite.

## 3. Specs, archive, commit

- [x] 3.1 Sync delta spec (line-item-estimation), validate, archive, one commit.
