# Proposal

## Why

Since `item-table-content-fit-columns`, user drags on the line-item table
snap back to the content width, so the column widths of the items tree can no
longer be adjusted with the mouse — reported as a bug. The columns should
still default to their content width (no stretch to full width), but the
user must be able to resize them like in every other table.

## What Changes

- `ColumnWidths` content-fit mode (`stretch_last=False`) becomes resizable:
  - saved widths are applied at construction again (restored on restart);
  - the automatic layout sizes every visible column to
    max(content minimum, persisted width, session override), so columns
    follow the content but keep user-set widths and are never narrower than
    their content;
  - a user drag on ANY visible column (including the last one and dynamic
    group columns) applies immediately, is clamped at the content minimum,
    and is persisted: registry columns by key under
    `columns/project-items` (restored on restart), dynamic group columns
    for the session only (they have no stable key);
  - the last column still does not absorb space — the table does not
    stretch to the full width unless the user widened columns manually.
- `project_detail._apply_group_columns` guards its programmatic initial
  section sizes with `begin_update`/`end_update`, so they are not mistaken
  for user drags.
- Spec: line-item-estimation replaces "Line-item table columns fit their
  content exactly" with a content-fit + user-resizable requirement.
  Tests updated: drag applies/persists/survives restart, clamp at minimum,
  persisted widths restored but raised to the content minimum when too small.

## Capabilities

### Modified Capabilities
- `line-item-estimation`: the line-item table's columns are content-fitted
  by default AND user-resizable by mouse drag (persisted where a stable
  column key exists).

## Impact

- `src/pinke/ui_columns.py` (content-fit mode resizable: apply saved widths,
  overrides, save on drag incl. last column)
- `src/pinke/project_detail.py` (guard programmatic group-column resizes)
- `openspec/specs/line-item-estimation/spec.md`
- `tests/test_project_detail.py` (drag/resize/persist/restart tests reworked)
