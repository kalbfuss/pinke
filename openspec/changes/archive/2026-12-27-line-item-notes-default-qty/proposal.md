# Proposal

## Why

Three small fixes in the line-item detail panel:

1. A newly created line item starts with an empty Qty field; the sensible
   default is "1".
2. The read-only "Total in local currency" / "Total" fields are `QLineEdit`s,
   so they look editable (frame, cursor). They should be plain labels.
3. Line items have no place for free notes. A "Notes" text field should be
   added at the end of the detail panel, its height draggable with the mouse
   and persisted — oriented at the project panel's "Description"
   `DescriptionField`. This needs a `notes` property in the data model.

## What Changes

- **Default Qty:** `show_new()` sets the Qty field to "1".
- **Totals as labels:** the two total fields become `QLabel`s
  (`total_local_value` / `total_default_value`); `update_totals()` sets
  their text. No editable appearance anymore.
- **Notes field:** `LineItem` gains a `notes` property (DB column
  `line_items.notes`, additive migration like the other columns; empty
  default). The line-item panel gets a `DescriptionField` labelled "Notes"
  at its end (below the form), height draggable and persisted under
  `itemPanel/notesHeight` (default 160 px). `add_line_item` /
  `update_line_item` take a `notes` parameter; the panel reads/writes it via
  `field_values()`.
- New msgid "Notes" (German "Notizen").

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Edit line items in a detail panel" (Notes field
  at the end, resizable persisted height; create mode starts with Qty "1"),
  "Show computed totals in the line-item panel" (totals are labels).
- `sqlite-persistence`: new requirement "Persist line-item notes".

## Impact

- `src/pinke/models.py`, `src/pinke/storage.py` (`notes` column, add/update
  params, `_to_line_item`).
- `src/pinke/ui_helpers.py` (notes height setting keys), `src/pinke/panels.py`
  (panel signature gains `settings`, notes field, qty default, total labels),
  `src/pinke/project_detail.py` (panel construction, save passes notes).
- `src/pinke/locale/`: "Notes" msgid added.
- Tests: totals-as-labels updates, qty default, notes roundtrip + drag/persist.
- Specs `line-item-estimation`, `sqlite-persistence` updated.
