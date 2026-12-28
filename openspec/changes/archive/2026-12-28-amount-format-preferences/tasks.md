# Tasks

## 1. i18n + models (core format state)

- [x] 1.1 `i18n.py`: setting keys `format/decimals` / `format/thousands_separator`, defaults (0 / true), `_active_decimals` / `_active_thousands_separator`, `set_number_format()`, getters, `resolve_number_format(settings)`; `amount_locale()` applies the group-separator option
- [x] 1.2 `models.py`: `format_amount` uses the configured decimals instead of hard-coded 2
- [x] 1.3 Tests: `test_i18n.py` (set/resolve/locale behavior), `test_models.py` (format_amount with defaults and overrides)

## 2. Preferences dialog + app wiring

- [x] 2.1 `dialogs.py`: General tab rows "Decimal places" (spin 0-6) and "Thousands separator" (checkbox) + separators-follow-language hint; prefill from settings; persist in `accept()`
- [x] 2.2 `app.py`: resolve format at startup; after Preferences accepted, re-resolve and refresh all screens
- [x] 2.3 Tests: dialog defaults/selected values/persistence; window applies saved format on startup and after accept; displayed totals re-render

## 3. Catalogs

- [x] 3.1 pybabel extract/update, German msgstrs for the new labels, delete obsolete entries, compile both domains

## 4. Test expectation updates

- [x] 4.1 conftest: reset the active number format around each test (default 0 decimals / separator on)
- [x] 4.2 Update all amount-display expectations across the UI test modules to the new default format
- [x] 4.3 Targeted modules, then the full suite

## 5. Workflow

- [x] 5.1 `openspec validate amount-format-preferences`, agent-driven merge into `openspec/specs/internationalization/spec.md`, `openspec validate --specs`, archive, single commit referencing `amount-format-preferences`
