# Design

## Context

`models.format_amount` renders every money amount. It formats via
`i18n.amount_locale()` (a `QLocale` mapped from the active language, with the
group separator currently always omitted) with a hard-coded precision of 2.
The language itself is global runtime state in `pinke.i18n` (`_active_language`,
set from QSettings at startup and re-applied by `MainWindow` after the
Preferences dialog). Number formatting is locale-driven, so the number-format
preference belongs in the same place.

## Decisions

- **Storage**: QSettings per user, outside the project database, like the
  language (`i18n/language`) and undo limit (`undo/max_steps`). New keys:
  `format/decimals` (int, default 0) and `format/thousands_separator` (bool,
  default true). The separator *characters* are not stored or configurable;
  they come from the language's `QLocale`.
- **Runtime state**: `pinke.i18n` gains `_active_decimals` /
  `_active_thousands_separator` with `set_number_format(decimals, group)` and
  getters, mirroring `set_language`. `amount_locale()` applies
  `QLocale.NumberOption.OmitGroupSeparator` when the group separator is off;
  `models.format_amount` passes the configured decimals to
  `QLocale.toString(value, "f", decimals)`. Models stay free of QSettings.
- **Resolution**: `resolve_number_format(settings)` reads and sanitizes the two
  keys (decimals clamped to 0-6, bool via the same INI-string-safe parsing as
  the app's other settings) and returns them; `MainWindow` calls
  `set_number_format(*resolve_number_format(self.settings))` at startup
  (next to `_resolve_language`) and again after the Preferences dialog is
  accepted, then `apply_language()` — every screen's `retranslate()` already
  ends in `refresh()`, so all displayed amounts re-render immediately.
- **Dialog**: the General tab of `PreferencesDialog` gets two form rows:
  "Decimal places" (`QSpinBox`, range 0-6) and "Thousands separator"
  (`QCheckBox`), prefilled from the saved settings, plus a hint label that
  the separators follow the selected language. `accept()` persists both keys.
  All labels go through `tr()`; German translations added to the catalog.
- **Parsing**: unchanged — `validation.parse_number` already accepts dot or
  comma as decimal separator and rejects group separators, so prefilled
  amounts round-trip regardless of the display format.
- **Rounding**: `QLocale.toString(v, "f", n)` rounds half away from zero
  (0.5 -> "1"), which matches commercial rounding expectations.

## Non-applicable qt-ui-design sections

- No new screen or layout: the settings are two rows in the existing General
  form, using native widgets, translated labels, and keyboard-editable inputs.
- Tests assert behavior (rendered amount strings, persisted keys, applied
  state), not geometry or styling, per the project rule against purely visual
  tests.

## Alternatives considered

- Letting users pick the separator characters directly: rejected — the request
  ties the separators to the language; only the count of decimals and the
  on/off of the group separator are user choices.
- Storing the format in the project database: rejected — it is a per-user UI
  preference, like language and undo limit, and must not be undoable data.
