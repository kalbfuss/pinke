# Tasks

## 1. Seed data + i18n

- [x] 1.1 `storage.py`: SEED_UNITS += m3/Volume, m2/Area, m/Length, kg/Mass
- [x] 1.2 `i18n.py`: declare the four new label msgids in `_declare_variable_msgids()`
- [x] 1.3 pybabel extract/update, German msgstrs, compile both domains

## 2. Tests

- [x] 2.1 Update seeded-unit expectations: test_storage.py (seed, restore, migration), test_undo.py, test_dialogs.py (units tab rows), test_project_detail.py (unit combo items)
- [x] 2.2 Targeted modules, then the full suite

## 3. Workflow

- [x] 3.1 `openspec validate`, agent-driven merge into the main spec, `openspec validate --specs`, archive, single commit referencing `seed-physical-units`
