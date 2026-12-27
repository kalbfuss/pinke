# Design

## Context

`LineItem.description` (models.py), the `line_items.description` DB column,
and the items tree's Description column already use "description". Only the
detail panel still says "Details": `details_label`/`details_input` widgets
and the `tr("Details")` msgid.

## Goals / Non-Goals

**Goals:** the line-item property is uniformly "Description" — panel widgets
`description_label`/`description_input`, label msgid "Description" (existing
catalog entry, German "Beschreibung"), model docstring, spec wording.

**Non-Goals:** no storage migration (the DB column is already
`description`); no change to the CBS entries' own "details" wording (that is
a different feature); scenario names in MODIFIED spec blocks are kept per
project convention, only their wording changes.

## Decisions

1. **Pure rename in the view layer:** `details_input` → `description_input`,
   `details_label` → `description_label` in `panels.py`; the focus call in
   `project_detail.py` follows. `field_values()` already keys the value as
   "description".
2. **i18n:** after the rename no `tr("Details")` remains; `pybabel update`
   marks the msgid obsolete, it is dropped from the catalog and compiled
   out. "Description" already exists in the catalogs.
3. **Tests:** rename attribute usages; the German label test expects
   "Beschreibung"; helper `_item_rows_by_details` becomes
   `_item_rows_by_description` (it reads the Description column).

## Risks / Mitigations

- The obsolete-msgid test (`test_i18n`) requires the catalog to match the
  extraction exactly; the obsolete entry is removed via `catalog.obsolete = {}`
  before compiling.
