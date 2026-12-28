# Proposal

## Why

Cost amounts are currently always rendered with exactly two decimals and no
group separator, hard-coded in `format_amount`. Users who estimate in whole
units (the common case for cost estimation) get noisy displays like
"1,234,567.89"-less "1234567.89" -> "1234567.89", and users who want a
thousands separator cannot get one. The number of decimal places and the use
of a thousands separator should be configurable in the Preferences dialog,
defaulting to 0 decimals with the thousands separator enabled. The separator
characters themselves (decimal and group) are not user-configurable: they
follow the interface language (dot/comma for English, comma/dot for German).

## What Changes

- The General tab of the Preferences dialog gains a "Decimal places" spin box
  (0-6, default 0) and a "Thousands separator" checkbox (default checked),
  persisted per user in QSettings (`format/decimals`,
  `format/thousands_separator`) like the language and undo-step preferences.
- `pinke.i18n` holds the active number format next to the active language;
  `amount_locale()` keeps deriving the locale (and thus both separator
  characters) from the language and applies the group-separator preference;
  `format_amount` uses the configured number of decimals (default 0) instead
  of a hard-coded 2.
- The main window resolves the saved format at startup and re-applies it (plus
  a full view refresh) when the Preferences dialog is confirmed, so all
  displayed amounts re-render immediately without a restart.
- Numeric input parsing is unchanged (both decimal separators accepted, no
  group separators in input).
- Spec scenarios and tests updated; German catalog extended for the new
  dialog labels.

## Capabilities

### Modified Capabilities
- `internationalization`: the number-format requirement becomes configurable
  (default 0 decimals, thousands separator on, separators from the language),
  plus a new requirement for the Preferences settings.

## Impact

- `src/pinke/i18n.py` (setting keys, defaults, active-format state, `amount_locale`)
- `src/pinke/models.py` (`format_amount` decimals)
- `src/pinke/dialogs.py` (Preferences General tab)
- `src/pinke/app.py` (resolve/apply the format at startup and after Preferences)
- `src/pinke/locale/de/LC_MESSAGES/pinke.po` (+ compiled .mo)
- `tests/` (conftest reset, test_models, test_i18n, preferences/app tests, all
  amount-display expectations)
