# Design

## Context

`ColumnConfig` (ui_columns.py) currently always creates the gear button and
manages visibility/order persistence for any table; the items tree used
`menu_popup=True` (ColumnsMenu), the overview uses the modal ColumnsDialog.
The user wants the items table's column configuration UI gone: fixed visible
columns (CBS code + Description + the dynamic group cost columns, which are
unchanged), no gear symbol.

## Decisions

- **`ColumnConfig(configurable=False)`** for the items tree:
  - no `QToolButton` is created (no `_place_button`, no table event filter, no
    `COLUMNS_BUTTON_STRIP` reservation — `ColumnWidths` gets `right_strip=0`);
  - `header.setSectionsMovable(False)` and no `sectionMoved` connection, so
    the order is not changeable and nothing is persisted under
    `columns/project-itemsOrder`;
  - `visible_keys()` returns the fixed `default_visible` and `order_keys()`
    the registry order — stored `columns/project-itemsVisible`/`...Order`
    settings are ignored (fixed columns regardless of stored configuration);
  - `retranslate()` only sets the tooltip when a button exists.
  - Column widths stay fully active: content-fitted, user-resizable by header
    boundary drags, persisted by column key under `columns/project-items`.
- **Remove the now-unused menu path**: `ColumnsMenu` is deleted from
  dialogs.py, and `menu_popup` / `menu_exclude_keys` / `open_menu` are removed
  from `ColumnConfig` (the overview's gear button keeps opening the modal
  `ColumnsDialog`, unchanged).
- **`DEFAULT_ITEM_COLUMNS = ("code", "description")`**; the Qty, Unit price,
  "Local total", and Currency columns exist but are always hidden in the items
  tree. `ITEM_COLUMNS` keeps all six registry columns (stable indices, width
  persistence by key, hidden-column handling) — only the visibility is fixed.
- **Spec**: "Configure the line-item table columns" is REMOVED and replaced by
  ADDED "Fixed columns of the line-item table"; "Default column visibility"
  becomes unconditional; the group-column persistence requirement is reworded
  to widths only.

## Non-applicable qt-ui-design sections

Motion/animation, embedded, and AI-specific sections do not apply. Keyboard
operability is preserved (no popup to escape anymore); the remaining header
drag interactions are unchanged.

## Risks

- Tests referencing `column_config.button` / `_columns_menu` for the items
  tree must be replaced by fixed-column assertions.
- `GroupHeaderBand` span alignment uses header section geometry — unaffected
  by the removed right strip (items tree is content-fit, `stretch_last=False`).
