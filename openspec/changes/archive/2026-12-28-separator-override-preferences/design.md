# Design

## Context

`amount_locale()` maps the active language to a `QLocale` and
`models.format_amount` renders via `QLocale.toString`. `QLocale` cannot
override its separator characters, so custom separators must be applied as a
post-processing step on the rendered text.

## Decisions

- **Model**: an override is either "follow the locale" (the default) or an
  explicit character. State in `pinke.i18n`:
  `_active_decimal_separator` / `_active_group_separator` are `str | None`
  (None = locale). `set_number_format(decimals, thousands_separator,
  decimal_separator=None, group_separator=None)`; overrides exposed via
  `decimal_separator_override()` / `group_separator_override()`.
- **Storage**: QSettings keys `format/custom_separators` (bool, default
  false), `format/decimal_separator`, `format/group_separator` (empty string =
  follow locale). `resolve_number_format(settings)` returns the 4-tuple
  (decimals, thousands_separator, decimal_override|None, group_override|None);
  `MainWindow`'s existing `set_number_format(*resolve_number_format(...))`
  call keeps working.
- **Rendering**: new `i18n.format_number(value)` renders with
  `amount_locale().toString(value, "f", decimals)` and then, if overrides
  are set, partitions the text at the locale's decimal point, replaces the
  locale's group separator in the integer part with the custom group
  character, and rejoins with the custom decimal character. Group first,
  decimal second, so a custom decimal character that equals the locale's
  group separator cannot clobber already-replaced groups. With 0 decimals no
  decimal point is rendered and only the group replacement applies.
  `models.format_amount` calls `format_number`.
- **Dialog**: the General tab gets a "Custom separators" checkbox (default
  off, persisted as `format/custom_separators`). When checked, the
  "Decimal separator" / "Group separator" QLineEdits (maxLength 1) are
  enabled, prefilled with the saved language's locale characters; when
  unchecked they are disabled and the stored characters are cleared.
  Accept validates via new rules in `validation.py`
  (`require_separator`: exactly one character; `require_distinct_separators`:
  the two must differ), shows an error label and stays open on invalid
  input — the same pattern as the other dialogs. All labels via `tr()`.
- **Parsing**: unchanged; `parse_number` still accepts dot and comma.

## Non-applicable qt-ui-design sections

- The new controls are two rows plus a checkbox in the existing General form:
  native widgets, translated labels, keyboard-editable, single-character
  fields. Tests assert behavior (persisted keys, rendered strings, error
  handling), not geometry, per the no-purely-visual-tests rule.

## Alternatives considered

- Always persisting explicit separator characters (fields prefilled with the
  locale defaults, no checkbox): rejected — accepting the dialog after a
  language change would silently freeze the old language's separators instead
  of following the new language. The checkbox makes "follow the locale" the
  explicit default and the override an explicit choice.
- Setting separators directly on QLocale: not possible (read-only).
