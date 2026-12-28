# Design

## Context

`LineItem` (models.py) carries `quantity`/`unit_price`; `line_total` =
qty*price, `project_total` sums converted totals. The line-item detail panel
(`LineItemEditorPanel`, panels.py) is a form (CBS code, description, qty,
unit price, currency, two read-only total labels) plus notes; the screen
(`ProjectDetailScreen`, project_detail.py) parses the numeric texts on Save
and builds the items tree (`ItemsTree`, fixed `ITEM_COLUMNS` with
`ColumnConfig`) where entry rows aggregate `total_default`. Projects have
phases and subprojects (own tables, `list_phases`/`list_subprojects`).
Storage is SQLAlchemy ORM; new tables are created by
`Base.metadata.create_all(checkfirst=True)` on startup, so a new ORM row
needs no alembic revision; versioned rows (`__versioned__ = {}`) join the
undo snapshots (`DatabaseState`).

## Goals / Non-Goals

**Goals:** (1) allocation table in the line-item detail panel per the
request (editable, combo-limited phase/subproject cells, numeric quantity,
variable rows with auto-append, unique combinations, computed read-only
colored total columns, grand totals below, height follows row count);
(2) items tree shows project-currency costs in columns grouped by phase
and subproject, each group with a grand total; (3) data model adapted.
**Non-Goals:** the static tree columns and `ColumnConfig` stay as they are
(dynamic group columns are appended after them and re-applied on every
refresh); no changes to the overview, totals computation
(`line_total`/`project_total`), or the project panel.

## Decisions

1. `LineItemAllocation(line_item_id, quantity, phase_id=None,
   subproject_id=None, id=None)` in models.py; ORM `LineItemAllocationRow`
   (table `line_item_allocations`, FKs with ondelete CASCADE, `__versioned__`),
   relationship `LineItemRow.allocations` with delete-orphan. `LineItem.quantity`
   remains the aggregate: `set_allocations` recomputes it as the sum of
   allocation quantities and recomputes `total_default`, so all existing
   total logic is untouched.
2. Storage: `allocations_for_item(item_id)` and `set_allocations(item_id,
   rows)`; `rows` = list of `(phase_id, subproject_id, quantity)`. Validation:
   quantities via `require_positive_quantity`, phase/subproject must belong
   to the item's project, combinations unique via the new
   `validation.require_unique_allocation_keys`. `set_allocations` is added
   to `UndoableStorage.MUTATING_METHODS`.
3. Panel: `alloc_table = QTableWidget` with 5 columns; a `QComboBox` delegate
   per phase/subproject column (entries: "—" = None + the project's phases /
   subprojects with their ids as item data); quantity column uses the default
   line editor (validated on Save via `parse_number`); the two total columns
   are read-only (`ItemIsEditable` off) with a distinct background (palette
   `Window` vs the editable `Base`) and are recomputed on every change:
   local = qty*price formatted in the item's currency, default = converted
   via `storage.convert_amount`. Editing the last row appends a new empty
   row (`itemChanged` guard while filling). Grand totals: two label/value
   pairs under the table reusing the existing "Total in local currency" /
   "Total" msgids. Table height adapts via `setFixedHeight(header +
   rows*rowHeight + frame)` on each change. `show_item` loads the stored
   allocations (a legacy item without allocations gets one row
   None/None/item.quantity); `field_values()` drops "quantity" and the screen
   computes it as the sum of parsed allocation quantities.
4. Tree: in `refresh()`, after the base columns are configured, append one
   column per phase (header = phase name), a "Grand total" column, one
   column per subproject, another "Grand total" column. Item rows carry the
   converted allocation total in their phase/subproject column; entry rows
   aggregate each column over their children; the grand-total columns carry
   the row's group sum. Dynamic columns get a fixed sensible width and are
   re-applied on every refresh (and on retranslate via refresh).
5. i18n: new msgids via tr(): "Project phase", "Subproject", "Quantity",
   "Grand total", "each project phase and subproject combination may be
   assigned only once"; pybabel extract/update + de translations + compile.

## qt-ui-design notes

Desktop app, native PySide6 widgets (QTableWidget with combo delegates,
read-only colored cells). Editable cells keep the default `Base` background;
computed cells get the `Window` background (theme-aware, no hardcoded
colors). Tab order follows the visual order; the table is reachable by
keyboard like any table. New strings go through tr() and are translated;
column headers are short and the table allows horizontal scrolling at the
240 px minimum layout width.
