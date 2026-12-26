# Design: alignment-and-line-item-editing

## Context

`make_table()`/`set_table_rows()` in `src/pinke/app.py` currently left-align
every cell (`Qt.AlignLeft | Qt.AlignVCenter`) and leave headers at the default
alignment. `LineItemDialog` in `src/pinke/dialogs.py` only inserts new items;
`Storage.update_line_item` already exists with the same validation as
`add_line_item`. See proposal.md for motivation and the delta specs for the
required behavior.

## Goals / Non-Goals

**Goals:**
- Per-column cell and header alignment driven by an explicit column type, not
  by guessing from cell text.
- One dialog class for both adding and editing line items.
- Double-click on a line-item row opens the edit dialog.

**Non-Goals:**
- No changes to storage, models, validation, or the database schema.
- No editing in other tables (CBS entries keep their selection-based form).
- No inline (in-cell) editing; tables stay read-only.

## Decisions

### 1. Explicit numeric-column list in `make_table`
`make_table(headers, numeric_columns=())` takes the indexes of numeric columns
and stores the per-column alignment; `set_table_rows` applies
`Qt.AlignRight | Qt.AlignVCenter` to numeric cells and
`Qt.AlignLeft | Qt.AlignVCenter` to text cells, and each header item gets
`setTextAlignment` matching its column. Call sites declare their numeric
columns: overview `(2,)` (Total), line items `(2, 3, 4)` (Qty, Unit price,
Total); the CBS tables declare none. Alternative considered: inferring
alignment from cell text (e.g. "looks like a number") — rejected as fragile
(CBS codes like `211.0` would misclassify).

### 2. Edit mode in `LineItemDialog` via an optional `item` parameter
`LineItemDialog(storage, project, parent=None, item=None)`: when `item` is
given, the dialog is titled "Edit item", prefills description, CBS code,
quantity, and unit price from the item, and `accept()` calls
`Storage.update_line_item` instead of `add_line_item`; the created/updated
item is exposed as `created_item` as today. Alternative considered: a separate
`EditLineItemDialog` class — rejected because it would duplicate the whole
form and validation wiring.

### 3. Double-click wiring in `ProjectDetailScreen`
`items_table.cellDoubleClicked` maps the row to the item id (existing
`_item_ids` list), loads the item, and opens `LineItemDialog` in edit mode;
on `Accepted` the screen refreshes, so the row and the total update. The
existing single-click selection and toolbar Delete are unchanged.

### 4. Header rename in the overview
`ProjectListScreen` uses the headers `["Project", "CBS", "Total"]`; the template
name values in the CBS column are unchanged.

## Risks / Trade-offs

- [Indented CBS code cells in the entry table rely on leading spaces plus left
  alignment] → the code column stays a text column, so indentation is
  unaffected.
- [Header alignment API differs across Qt versions] → `QTableWidgetItem`
  `setTextAlignment` on the horizontal header items is stable across the
  pinned PySide6 6.12; verified by tests.
- [Edit dialog and add dialog share one class] → mode is explicit via the
  `item` parameter; tests cover both modes so a regression in one is caught.

## Migration Plan

No data migration; UI-only change. Roll back with `git revert` of the change
commit. Existing tests asserting left alignment or the old header name are
updated in the same change.

## Open Questions

None.
