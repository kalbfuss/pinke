# Proposal

## Why

Line items are entered as quantity x unit price, but the quantity has no
unit of measure: a line of "8 x 120.00" does not say whether that is 8
work hours, 8 pieces, or 8 square meters. Users need a per-line "Unit of
measure" property, editable in the project detail view, with the
available units configurable in the Preferences dialog.

## What Changes

- **Unit of measure per line item:** every line item gets an optional
  `unit_code` referencing a configured unit (e.g. "h", "pc"). The line-item
  detail panel gains a combobox labeled "Unit of measure" directly above
  the "Unit price" field; it lists the configured units plus an empty
  "no unit" entry, defaults to "no unit" for new items, and is prefilled
  with the item's unit in edit mode. Saving persists the selection.
- **Configurable units in the Preferences dialog:** a new "Units of measure"
  tab lists the configured units (code and label) with add/edit/delete,
  mirroring the Currencies tab. Each unit has a short unique code and a
  label. Deleting a unit that line items still reference is rejected.
- **Seed units:** on a fresh database the units table is seeded with
  "h" ("Work hours") and "pc" ("Pieces"); seed labels are English source
  texts translated via the UI catalog.
- **Persistence:** a new versioned `units` table and a nullable
  `line_items.unit_code` column (added to existing databases by the
  startup migration). Unit add/edit/delete are undoable like currencies.

## Capabilities

### New Capabilities
- `units-of-measure`: configurable units of measure (code + label) managed
  in the Preferences dialog, seeded with h/pc, stored in the database and
  protected against deletion while in use.

### Modified Capabilities
- `line-item-estimation`: line items carry an optional unit of measure,
  edited via a combobox in the detail panel above the Unit price field.
- `sqlite-persistence`: new `units` table, new `line_items.unit_code`
  column, unit seeding, migration of existing databases.
- `undo-redo`: `create_unit`, `update_unit`, and `delete_unit` are recorded
  mutating methods.

## Impact

- `src/pinke/models.py`: new `Unit` model, `LineItem.unit_code`.
- `src/pinke/validation.py`: new `require_unit_code` rule.
- `src/pinke/storage.py`: `units` table + versioning orders, seeding,
  unit CRUD, `line_items.unit_code` column + migration, unit-aware
  add/update line item, clone copies the unit.
- `src/pinke/undo.py`: register the three unit methods.
- `src/pinke/panels.py`: unit combobox in `LineItemEditorPanel` above the
  price field, `fill_unit_combo`/`selected_unit_code` helpers.
- `src/pinke/project_detail.py`: pass the unit code through the save path.
- `src/pinke/dialogs.py`: `UnitDialog`, `UnitsTab`, new tab in
  `PreferencesDialog`.
- `src/pinke/i18n.py` + `src/pinke/locale/`: new msgids, seed-label
  declarations, German translations, recompiled catalogs.
- `tests/`, specs as listed above.
