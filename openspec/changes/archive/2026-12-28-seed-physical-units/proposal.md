# Proposal

## Why

The built-in units of measure currently cover only "h" (Work hours) and "pc"
(Pieces). Cost estimation needs the common physical units: volume (m3), area
(m2), length (m), and mass (kg).

## What Changes

- `SEED_UNITS` in `src/pinke/storage.py` gains ("m3", "Volume"),
  ("m2", "Area"), ("m", "Length"), and ("kg", "Mass"), after the existing
  entries. Like the current seeds, they are added only to an empty units
  table (fresh databases); existing databases stay untouched.
- The new labels are English source texts translated via `tr()` at display
  time: declared in `i18n._declare_variable_msgids()`, German translations
  added to the catalog (Volume -> Volumen, Area -> Flaeche, Length ->
  Laenge, Mass -> Masse).
- Spec scenarios and tests updated.

## Capabilities

### Modified Capabilities
- `units-of-measure`: the seed requirement lists the four additional units.

## Impact

- `src/pinke/storage.py` (SEED_UNITS)
- `src/pinke/i18n.py` (declared msgids)
- `src/pinke/locale/de/LC_MESSAGES/pinke.po` (+ .mo)
- `tests/test_storage.py`, `tests/test_undo.py`, `tests/test_dialogs.py`,
  `tests/test_project_detail.py` (seeded-unit expectations)
