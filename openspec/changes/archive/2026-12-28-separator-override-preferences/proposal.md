# Proposal

## Why

The number format in Preferences currently lets users choose the number of
decimal places and whether a thousands separator is shown, but the separator
characters themselves always come from the interface language's locale. When
those defaults are not suitable (e.g. a user wants "." as group separator in
a German UI, or a space as group separator), there is no way to override
them. The separators should be overridable in the Preferences dialog.

## What Changes

- The General tab of the Preferences dialog gains a "Custom separators"
  checkbox (default off). When checked, two single-character fields "Decimal
  separator" and "Group separator" are enabled, prefilled with the locale
  defaults of the saved language; the entered characters are validated
  (exactly one character each, and the two must differ) and persisted per
  user in QSettings (`format/custom_separators`, `format/decimal_separator`,
  `format/group_separator`). When unchecked, the separators follow the
  language locale as before and the stored characters are cleared.
- `pinke.i18n` holds the separator overrides next to the other format state;
  a new `format_number()` applies them on top of the locale-based rendering
  (QLocale itself cannot override separator characters). `format_amount`
  uses it, so all displayed amounts honor the overrides immediately.
- Spec scenarios, validation rules, German catalog, and tests updated.

## Capabilities

### Modified Capabilities
- `internationalization`: the Preferences number-format requirement gains the
  separator override; new requirement for the custom separators.

## Impact

- `src/pinke/i18n.py` (override state, `resolve_number_format`, `format_number`)
- `src/pinke/models.py` (`format_amount`)
- `src/pinke/validation.py` (separator rules)
- `src/pinke/dialogs.py` (Preferences General tab, validation on accept)
- `src/pinke/locale/de/LC_MESSAGES/pinke.po` (+ .mo)
- `tests/` (test_i18n, test_models, test_validation, test_main_window)
