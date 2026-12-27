# Design

## Shared column configuration (app.py, new `ColumnConfig`)

The overview's column machinery moves into a reusable `ColumnConfig`
(QObject) used by both `ProjectListScreen` (overview tree) and
`ProjectDetailScreen` (items table):

- Constructor: `ColumnConfig(table, settings, key, columns, sort=None,
  default_visible=None)`. `columns` is the `(key, label msgid, locked)`
  registry; `key` derives the settings keys `columns/<key>Visible`,
  `columns/<key>Order` and the widths key `columns/<key>` (the overview
  keeps its existing keys, so no migration).
- Applies the persisted order and visibility at construction, then creates
  `ColumnWidths(table, settings, key, right_strip=COLUMNS_BUTTON_STRIP,
  column_keys=<registry keys>)` as `self.column_widths`.
- Creates the gear button as a child of the table, places it at the
  header's right end, and repositions it via an event filter on table
  resizes (moves out of the screens).
- Owns the `sectionMoved` handler: locked column kept first (guard flag
  against the nested emission), order persisted, layout refreshed; an
  `_applying` guard silences the handler during programmatic application.
- `open_dialog()` runs the `ColumnsDialog` with the current visibility and
  order, persists both on acceptance, and applies them; hiding the sorted
  column clears the passed `sort` (TableSort/TreeSort).
- `visible_keys()` / `order_keys()` sanitize the stored settings (known
  keys, deduplicated, locked key forced first, missing appended in registry
  order, absent setting → `default_visible` or all keys).
- `retranslate()` sets the button tooltip.

`ProjectListScreen` drops its private column methods, flags, and event
filter; it keeps `self.columns_button = self.column_config.button` as an
alias (tests reference it) and passes `sort=self.sort`.

## Items table columns (app.py)

- `ITEM_COLUMNS` registry: `("code", "CBS code", True)` (locked first, the
  analog of the overview's Name), `("description", "Description", False)`
  (the CBS entry's title from the template), `("details", "Details",
  False)` (the line item's own text, renamed), `("qty", "Qty", False)`,
  `("price", "Unit price", False)`, `("total", "Total", False)`.
- Default visible: all six. Numeric columns: qty, price, total (logical
  indices 3, 4, 5). Qty stays a preformatted string cell (not money);
  price and total stay raw floats for numeric sorting and currency
  rendering.
- `ProjectDetailScreen.refresh()` builds six-cell rows; the Description
  cell is the localized title (`localized_entry_title`) of the template
  entry matching the item's CBS code ("" when no match).

## Line item detail panel (app.py, new `LineItemEditorPanel`)

- Oriented at `ProjectEditorPanel`: close symbol (×) top-right, form with
  CBS code combo (template entries, indented labels via
  `localized_entry_label`/`entry_depths`), Details input, Qty input, Unit
  price input, error label, Save/Delete buttons; `shown` signal for width
  restore; `retranslate()`; all texts via `tr()` ("Details" is the new
  msgid for the line item's text).
- Modes: `show_new(project)` (create; Delete hidden) and
  `show_item(project, item)` (edit; prefilled). `field_values()` returns
  the raw field texts plus the selected CBS code; `item_id` holds the
  edited item's id in edit mode.
- The panel is pure presentation; `ProjectDetailScreen._save_item_panel`
  parses quantity/price (`parse_number`), calls
  `add_line_item`/`update_line_item`, and shows ValidationError texts in
  the panel — the controller-coordination pattern of `_save_panel`.

## ProjectDetailScreen rework (app.py)

- Layout: header (title + template), total label, then a horizontal
  `QSplitter` with the items table left and the panel container right
  (panel hidden initially), then the error label.
- Selection: `_on_selection` records the selected item id and shows the
  panel in edit mode (mirroring the overview's `_show_panel_for`);
  `itemClicked` re-shows the panel even for an already-selected row; the
  close symbol hides the panel; Add item opens create mode.
- Panel width: draggable splitter left edge, persisted under a new setting
  key `itemPanel/width` with the same minimum/default and zero-timer apply
  pattern as the project panel.
- Delete: panel Delete button and toolbar Delete keep the existing
  no-confirmation semantics for line items.
- The double-click handler and `edit_item` are removed; `LineItemDialog`
  is deleted from dialogs.py.

## Storage and validation (storage.py)

- `add_line_item`/`update_line_item`: the description is optional —
  `(description or "").strip()` replaces `require_non_empty`. Quantity,
  price, and CBS-code rules are unchanged. The model field keeps its
  internal name `description`; only user-facing texts rename to "Details".

## i18n

- New msgid "Details" (German "Details"), used literally in the panel and
  as an items-table header.
- Removed with the dialog: "Edit item", "Price", "line item does not
  exist" — deleted from the German catalog (the catalog test forbids
  obsolete msgids).
- Lowercase "description" leaves `_declare_variable_msgids` (its only
  variable lookup was the removed line-item non-empty check) and is
  deleted from the catalog.
- "CBS code" and "Qty" lose their last literal usage with the dialog and
  become variable-looked-up header msgids: declared in
  `_declare_variable_msgids`.
- pybabel extract/update, German msgstr for "Details", compile both
  domains; the catalog test (extracted == translated, no obsolete) is the
  safety net.

## Out of scope

- No delete confirmation for line items (existing semantics kept).
- The internal model/storage field name stays `description`.
- No column configuration for the CBS templates/entries tables.
