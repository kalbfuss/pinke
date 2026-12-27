# Proposal

## Why

An audit of the current GUI against the project-local `qt-ui-design` skill
found one WCAG violation and several frictions: error texts use pure red
(`color: red`, ~4.0:1 contrast on light backgrounds, below the required
4.5:1) from a helper duplicated in two modules; all text uses the default
font with no typographic hierarchy; monetary amounts hardcode the dot
decimal separator regardless of the active language; the detail panel's
close symbol comes last in tab order although it sits visually first, its
target size is not guaranteed to reach the WCAG 24×24 px minimum, and the
fixed-width panel's labels cannot wrap for longer translations.

## What Changes

- New module `src/pinke/uistyle.py` with the skill's desktop guidelines as
  code: typographic roles derived from the system font (point size, so OS
  font scaling is respected) and a semantic, contrast-safe error color token
  (light and dark backgrounds) behind one shared `make_error_label`.
- Screen titles get the title type role; both error-label helpers are
  replaced by the shared one.
- `format_amount` formats via `QLocale` for the active interface language
  (dot for English, comma for German, no group separators); `parse_number`
  accepts the comma decimal separator so prefilled fields round-trip.
- The panel's close symbol is created first (tab order follows the visual
  order), gets a 24×24 px minimum target, and the panel's form labels wrap.
- AGENTS.md records the standing rule: the `qt-ui-design` skill must be
  considered for every future GUI adjustment.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `app-shell`: new requirement for accessible typography, semantic colors,
  interaction target sizes, and keyboard tab order.
- `internationalization`: new requirement for locale-aware number formats.

## Impact

- New `src/pinke/uistyle.py`; touched: `src/pinke/i18n.py`,
  `src/pinke/models.py`, `src/pinke/validation.py`, `src/pinke/app.py`,
  `src/pinke/dialogs.py`, `AGENTS.md`, tests (`test_uistyle.py` new,
  `test_models.py`, `test_validation.py`, `test_app.py`).
- No storage, catalog, or spec-text changes beyond the two ADDED deltas.
