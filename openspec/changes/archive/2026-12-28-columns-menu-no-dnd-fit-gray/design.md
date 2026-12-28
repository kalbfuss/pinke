# Design

## Context

The items tree's gear button opens `ColumnsMenu` (a `QMenu` with a
`QWidgetAction` holding a checkable `QListWidget`) directly under the
button (`ColumnConfig.open_menu`, `menu_popup=True` in project_detail.py).
The overview keeps the modal `ColumnsDialog` with Up/Down buttons; only the
popup menu changes.

## Decisions

- **No drag'n'drop in the menu.** Remove `setDragDropMode(InternalMove)`,
  the `ItemIsDragEnabled` flag, the `rowsMoved` handler, and the locked-row
  fix-up (`_fixing`). Entries are plain checkable rows; every check toggle
  applies immediately via `on_apply`. Reordering stays with the movable
  header sections (`sectionMoved` → `_save_column_order`), which already
  persists the order. The spec requirement for menu drag'n'drop is removed.
- **Auto-size with margin.** Drop the fixed `setMinimumWidth(220)` /
  `setMinimumHeight(min(320, …))`. Instead, size the list to its content:
  width = widest entry (`QListView.sizeHintForIndex`, includes the checkbox),
  height = one `sizeHintForRow` per entry + frame. The list is wrapped in
  a container widget with `contentsMargins` (the sufficient gray margin
  around the list); the `QMenu` sizes itself to the `QWidgetAction`'s
  default widget. Translated labels are measured, so text expansion is
  covered automatically.
- **Dialog-gray background.** `QMenu` popups do not use the dialogs'
  window gray on every style, so paint it explicitly: a stylesheet on the
  menu setting `background-color` of `QMenu` and `QListWidget` to
  `QApplication.palette().color(QPalette.ColorRole.Window)` — the same role
  the `QDialog`s use, so light and dark themes stay consistent and the
  text keeps its contrast.
- **Excluded columns.** `ColumnConfig` gains `menu_exclude_keys` (default
  empty); `open_menu` passes it to `ColumnsMenu` as `exclude_keys`.
  Excluded keys get no row in the list, but `ordered_keys()`/`visible_keys()`
  still report them (re-inserted at their persisted positions / kept in the
  persisted visibility), so applying a menu change never disturbs them.
  project_detail.py passes `menu_exclude_keys=("total",)` so "Local total"
  is filtered out of the list of possible columns while the column itself
  stays in the tree (hidden by default, project-currency total lives in the
  dynamic "Grand total" column).
- **Persistence.** Unchanged mechanism: `_apply_configuration` writes
  `columns/<key>Visible` and `columns/<key>Order` to QSettings on every menu
  change; header drags persist the order via `_save_column_order`; both are
  restored at construction.

## Non-applicable qt-ui-design sections

Motion/animation, embedded constraints, and AI-specific UX do not apply to
this small popup change. Applied: semantic color role (Window) instead of a
hardcoded gray, keyboard operability (the list stays focusable, checkable
rows toggle with Space), text expansion (content-measured width).

## Risks

- `sizeHintForIndex`/`sizeHintForRow` need the items populated first —
  sizing happens after the rows are added.
- The stylesheet must cover both the `QMenu` and the embedded `QListWidget`
  (the viewport would otherwise stay white).
