# Tasks

## 1. Models and validation (src/pinke/models.py, src/pinke/validation.py)

- [x] 1.1 `Currency` dataclass, `PREFIX`/`SUFFIX` constants, and
  `format_amount(value, currency=None)` with symbol/code placement rules.
- [x] 1.2 Currency code and symbol-position validation in `validation.py`,
  shared by UI and storage.

## 2. Storage (src/pinke/storage.py, src/pinke/undo.py)

- [x] 2.1 `CurrencyRow` table, `ProjectRow.currency_code`, `Project.currency_code`,
  `_to_project`, seeding (CHF/EUR/USD), backfill of NULL project currencies.
- [x] 2.2 Currency CRUD with validation; `create_project`/`update_project`
  currency handling; `_clone_project` carries the currency.
- [x] 2.3 Snapshot/restore integration and undo registration of the currency
  mutations.

## 3. UI (src/pinke/dialogs.py, src/pinke/app.py)

- [x] 3.1 `CurrencyDialog` (add/edit one currency) and the tabbed
  `PreferencesDialog` with a "Currencies" tab (table + Add/Edit/Delete,
  storage-backed, confirmation on delete, error label).
- [x] 3.2 Project panel currency combo (load/show/field_values/retranslate).
- [x] 3.3 Currency-aware formatting in the overview Total column and the
  project detail screen; `_open_preferences` passes the storage.

## 4. i18n

- [x] 4.1 pybabel extract/update, German msgstrs for all new msgids, compile
  both domains, commit .po and .mo.

## 5. Tests

- [x] 5.1 New tests: models formatting, validation, storage (seeding,
  backfill, CRUD, migration, snapshot), undo, preferences currency tab,
  panel picker, overview/detail formatting.
- [x] 5.2 Update existing amount assertions to the default CHF format;
  update PreferencesDialog constructor call sites.
- [x] 5.3 Targeted tests, then exactly one full suite run
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest -q`).

## 6. Workflow

- [x] 6.1 `openspec validate --strict project-currencies`, archive
  (`openspec archive -y` syncs the new capability and archives), and exactly
  one git commit at the end referencing the change name.
