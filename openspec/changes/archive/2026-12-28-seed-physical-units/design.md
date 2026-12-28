# Design

## Context

Built-in units of measure are seeded into an empty `units` table on first
start (`Storage._seed_units` over `SEED_UNITS`); existing tables are left
untouched (spec'd behavior, with a migration test covering legacy databases).
Seed labels are English source texts translated via `tr()` at display time
and must be declared in `i18n._declare_variable_msgids()` so pybabel keeps
them in the catalogs.

## Decisions

- Add the four units to `SEED_UNITS` in the order given: m3/Volume, m2/Area,
  m/Length, kg/Mass, after h and pc. Codes follow the `require_unit_code`
  rules (short, <= 16 chars) — "m3"/"m2" are used instead of superscript
  glyphs for plain-text safety, consistent with "pc".
- No migration for existing databases: the spec explicitly leaves a non-empty
  units table untouched; users add the new units via the Units tab if needed.
- German translations: Volume -> "Volumen", Area -> "Fläche",
  Length -> "Länge", Mass -> "Masse".
