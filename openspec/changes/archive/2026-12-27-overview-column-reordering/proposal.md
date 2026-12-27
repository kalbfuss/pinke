# Proposal

## Why

The overview columns are configurable in visibility, but their order is
fixed by the registry. Users who want the Total column next to the name or
the sponsor at the far right cannot arrange that. Additionally, the saved
column widths are stored positionally, so any reordering would misalign the
persisted widths with their columns.

## What Changes

- The overview tree's header sections become movable: users drag columns to
  reorder them. The Name column always stays first — dragging it away or
  dragging another column to the front pulls it back to position one.
- The column order is persisted in the preferences (QSettings key
  `columns/overviewOrder`) and restored on the next start.
- Column widths are now persisted by column identity ("key:width" pairs)
  instead of by position, so a width stays with its column across
  reordering, hiding, and restarts. The automatic layout treats the last
  VISIBLE column in visual order as the absorbing one.
- Sorting, visibility, and the gear-button dialog keep working unchanged:
  all of them operate on stable logical column indices.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-management`: new requirement for reordering the overview columns
  and identity-based width persistence.

## Impact

- `src/pinke/app.py`: `OVERVIEW_ORDER_SETTING_KEY`, name/total column index
  constants, key-to-index map; header sections movable with a
  `sectionMoved` handler enforcing Name-first and persisting the order;
  `ColumnWidths` gains optional `column_keys` (identity-based persistence),
  visual-ordered visible columns, and a public `refresh_layout()`.
- `tests/test_app.py`: new tests for reordering, the Name-first invariant,
  order persistence, and identity-based widths.
- No dialog, i18n, or storage changes.
