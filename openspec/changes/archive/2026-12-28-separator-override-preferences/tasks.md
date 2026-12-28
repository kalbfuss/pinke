# Tasks

## 1. i18n + validation (core override state)

- [x] 1.1 `i18n.py`: `format/custom_separators`, `format/decimal_separator`, `format/group_separator` keys; override state in `set_number_format()` (4 args) + getters; `resolve_number_format()` returns the 4-tuple; new `format_number()` applying overrides after locale rendering
- [x] 1.2 `validation.py`: `require_separator()` + `require_distinct_separators()`; declare the new field-name msgids in `i18n._declare_variable_msgids()`
- [x] 1.3 `models.py`: `format_amount` uses `format_number`
- [x] 1.4 Tests: `test_i18n.py` (state, resolve, format_number), `test_validation.py`, `test_models.py`

## 2. Preferences dialog + app wiring

- [x] 2.1 `dialogs.py`: "Custom separators" checkbox + two single-char fields (enabled/disabled, prefilled from the saved language's locale), error label, validated `save_preferences()` with stay-open-on-error; persist/clear the new keys
- [x] 2.2 `app.py`: no call-site change needed (4-tuple unpack); verify startup + after-accept apply
- [x] 2.3 Tests: dialog defaults, enable/disable behavior, invalid input stays open, immediate re-render, persistence across restart

## 3. Catalogs

- [x] 3.1 pybabel extract/update, German msgstrs, compile both domains

## 4. Test updates + full suite

- [x] 4.1 conftest reset covers the overrides (defaults None)
- [x] 4.2 Targeted modules, then the full suite

## 5. Workflow

- [x] 5.1 `openspec validate`, agent-driven merge into the main spec, `openspec validate --specs`, archive, single commit referencing `separator-override-preferences`
