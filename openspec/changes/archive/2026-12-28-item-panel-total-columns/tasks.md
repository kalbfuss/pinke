# Tasks

## 1. Panel column logic (panels.py)

- [x] 1.1 Extend `_apply_alloc_headers` to compute use_unit/currency state, set the local column label ("Total" when currencies match, else "Local total"), and set `setColumnHidden` for both total columns per the rules; call it from `update_totals` so every state change re-applies it
- [x] 1.2 Rename the msgid "Total in local currency" to "Local total" in panels.py, ui_columns.py (`ITEM_COLUMNS`), and i18n.py `_declare_variable_msgids`; update related docstrings

## 2. i18n catalogs

- [x] 2.1 `pybabel extract` + `update`, set German msgstr for "Local total" ("Lokalsumme"), remove the obsolete entry, compile both domains (pinke, pinke-bkp)

## 3. Tests

- [x] 3.1 Update existing header/visibility assertions in tests/test_exchange_rates.py and tests/test_project_detail.py to the new labels/rules
- [x] 3.2 Add functional tests for the four matrix cells (unit/foreign, unit/same, direct/foreign, direct/same) asserting visibility, labels, and computed cell values
- [x] 3.3 Run targeted modules (test_project_detail.py, test_exchange_rates.py, test_dialogs.py), then the full suite

## 4. Workflow

- [x] 4.1 `openspec validate` + sync specs, archive the change, single commit referencing `item-panel-total-columns`
