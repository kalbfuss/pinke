# Tasks

## 1. Domain model, validation, storage

- [ ] 1.1 `models.py`: add `Unit` dataclass (code, label, id) and `LineItem.unit_code` (None = no unit)
- [ ] 1.2 `validation.py`: add `require_unit_code` (non-empty, <= 16 chars)
- [ ] 1.3 `storage.py`: `UnitRow` + versioning orders, `SEED_UNITS` + `_seed_units()`, `line_items.unit_code` column, unit CRUD (`list_units`/`get_unit`/`create_unit`/`update_unit`/`delete_unit` with in-use protection), `_require_unit`, unit-aware `add_line_item`/`update_line_item`, `_to_line_item`, `_clone_project`
- [ ] 1.4 `undo.py`: register `create_unit`, `update_unit`, `delete_unit` in `MUTATING_METHODS`

## 2. UI

- [ ] 2.1 `panels.py`: `fill_unit_combo`/`selected_unit_code` helpers; unit label + combobox in `LineItemEditorPanel` above Unit price (form order, retranslate, show_new/show_item, `field_values`)
- [ ] 2.2 `project_detail.py`: pass `unit_code` through `_save_item_panel`
- [ ] 2.3 `dialogs.py`: `UnitDialog`, `UnitsTab`, "Units of measure" tab in `PreferencesDialog`
- [ ] 2.4 `i18n.py`: declare seed-label msgids; refresh .pot/.po, fill German msgstrs, recompile catalogs

## 3. Tests

- [ ] 3.1 `test_storage.py`: unit seeding, CRUD, duplicate/invalid code, in-use delete rejection, line-item unit add/update/keep/clear, clone copies unit, migration, snapshot/restore
- [ ] 3.2 `test_validation.py`: `require_unit_code`
- [ ] 3.3 `test_undo.py`: unit operations recorded and undoable
- [ ] 3.4 `test_dialogs.py`: `UnitDialog` add/edit/reject, `UnitsTab` list/add/delete/in-use error, preferences tabs
- [ ] 3.5 `test_project_detail.py`: combobox above Unit price, default/prefill, save persists unit
- [ ] 3.6 `test_versioning.py`/`test_i18n.py`: units history table, declared msgids

## 4. Verify and ship

- [ ] 4.1 Run targeted test modules, then one full suite (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`)
- [ ] 4.2 `openspec validate`, sync specs, archive the change, single commit
