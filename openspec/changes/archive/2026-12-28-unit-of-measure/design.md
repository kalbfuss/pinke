# Design

## Context

Line items are edited in `LineItemEditorPanel` (`panels.py`), a
`QFormLayout` of label/field rows (CBS code, Description, Unit price,
Currency) followed by the allocation table; the owning
`ProjectDetailScreen` reads `field_values()` and calls the storage.
Configurable reference data already exists for currencies: a versioned
`currencies` table in SQLite, a `CurrenciesTab` + `CurrencyDialog` in the
Preferences dialog (`dialogs.py`), storage CRUD with in-use delete
protection, and undo registration in `UndoableStorage.MUTATING_METHODS`.
Units of measure follow exactly that pattern. See proposal.md for
motivation.

## Goals / Non-Goals

**Goals:**
- Optional `unit_code` on each line item, edited via a combobox in the
  detail panel directly above "Unit price".
- Units configurable in a new "Units of measure" Preferences tab, seeded
  with h/Work hours and pc/Pieces.
- Existing databases migrate additively; unit changes are undoable.

**Non-Goals:**
- No new column in the items tree (the unit is edited in the panel only).
- No per-project unit lists; units are global, like currencies.
- No default unit for new line items (they start with "no unit").

## Decisions

- **Units live in the database, not QSettings.** Line items reference a
  unit code, so deletion must be guarded against use and undo must restore
  units — both come free with the versioned-table + `MUTATING_METHODS`
  pattern that currencies already use. The Preferences dialog already has the
  storage, so the new tab operates on it directly.
- **Schema:** new versioned `units` table (`id`, unique `code`
  `String(16)`, `label` `String` default ""), domain model `Unit(code, label,
  id)`, row class `UnitRow`; `line_items.unit_code` nullable `String(16)`
  (NULL = no unit). The existing `_migrate()` adds the column to old
  databases and `create_all` creates the new table + its `_version` table;
  `_seed_units()` fills an empty units table with `SEED_UNITS`
  (`[("h", "Work hours"), ("pc", "Pieces")]`), mirroring `_seed_currencies()`.
- **Seed labels are English msgids translated at display time** via
  `tr(unit.label)`; both are declared in `i18n._declare_variable_msgids()`
  so pybabel keeps them. User-added labels pass through `tr()` unchanged.
- **Validation:** `require_unit_code()` in `validation.py` — stripped,
  non-empty, at most 16 characters (allows "m²", "h", "pc"). Storage
  `create_unit` rejects duplicates via `_commit_unique("unit code {code!r}
  already exists")`; `_require_unit()` rejects unknown codes like
  `_require_currency()`.
- **Storage semantics:** `add_line_item(..., unit_code=None)` stores NULL
  when empty; `update_line_item(..., unit_code=None)` keeps the current
  unit, any string (including "") is validated and stored ("" clears to
  NULL) — the same keep-on-None convention as `currency_code`. `delete_unit`
  rejects codes still referenced by `line_items.unit_code`.
  `_clone_project` copies `unit_code`; `UnitRow` joins
  `DATA_ROW_CLASSES`/`INSERT_ORDER`/`UPDATE_ORDER`/`DELETE_ORDER`.
- **Panel:** new `unit_label` + `unit_combo` (`QComboBox`) inserted into the
  form between Description and Unit price (creation order = tab order =
  visual order, per the qt-ui-design guidelines). Helpers next to
  `fill_currency_combo`: `fill_unit_combo(combo, storage)` adds a leading
  "—" entry (`userData=None`, no unit) then one "code (label)" entry per
  unit; `selected_unit_code(combo)` returns the code or "" for the empty
  entry. `show_new` selects the empty entry; `show_item` selects
  `item.unit_code` (fallback: empty entry); `retranslate` re-labels the
  combo and refills it preserving the selection (labels are translated).
  `field_values()` gains `"unit_code"`.
- **Controller:** `ProjectDetailScreen._save_item_panel` passes
  `values["unit_code"]` to `add_line_item`/`update_line_item`.
- **Preferences dialog:** `UnitDialog` (code + label fields, code read-only
  in edit mode, `save_unit()` exposed for tests, stays open on errors) and
  `UnitsTab` (table Code/Label, Add/Edit/Delete buttons, confirmation on
  delete, storage errors in the error label) mirror the currency classes;
  `PreferencesDialog` adds the tab as "Units of measure" after "Currencies".
- **Undo:** `create_unit`, `update_unit`, `delete_unit` are added to
  `UndoableStorage.MUTATING_METHODS`.
- **i18n:** new msgids via `tr()`/`trf()` ("Unit of measure", "Units of
  measure", "Add unit", "Edit unit", "Delete unit", "Label", "select a unit
  first", 'Delete unit "{code}"?', validation and storage messages); the
  .pot/.po are refreshed with pybabel, German msgstrs filled in, both domains
  recompiled.

## Risks / Trade-offs

- Deleting a unit in use is rejected rather than cascading: consistent with
  currencies, and undo restores everything anyway.
- The unit is not shown in the items tree; if users later want it there,
  a column can be added via the existing column registry.
