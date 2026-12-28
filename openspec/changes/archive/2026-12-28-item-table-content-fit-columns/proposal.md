# Proposal

## Why

In the line-item table (the items tree of the project detail view), the last
column always absorbs the remaining space, so the table always spans the full
available width. The columns should instead each be exactly as wide as their
content needs (header label plus cell texts), leaving unused space empty at
the right when the window is wider than the content.

## What Changes

- `ColumnWidths` gains a ``stretch_last`` flag (default True, unchanged
  behavior). With ``stretch_last=False`` the table is content-fitted: every
  visible column is set to its content-based minimum at each layout pass, the
  last column no longer absorbs space, persisted widths are not applied, and
  user drags snap back to the content width (nothing is persisted).
- `ColumnConfig` passes the flag through; the items tree
  (``project-items``) is constructed with ``stretch_last=False``. The overview
  tree and all other tables keep the stretch behavior.
- Dynamic group columns (phase/subproject/Grand total) are content-fitted
  like the static columns.
- Spec: app-shell's full-width requirement notes the line-item-table exception;
  line-item-estimation gains the content-fit requirement. Tests updated/added.

## Capabilities

### Modified Capabilities
- `app-shell`: "Tables use the full available width" gains the line-item
  table exception.

### Added Capabilities
- `line-item-estimation`: the line-item table's columns are exactly
  content-fitted.

## Impact

- `src/pinke/ui_columns.py` (ColumnWidths/ColumnConfig flag)
- `src/pinke/project_detail.py` (items tree uses stretch_last=False)
- `openspec/specs/app-shell/spec.md`, `openspec/specs/line-item-estimation/spec.md`
- `tests/test_project_detail.py` (content-fit tests; persisted-widths regression test adapted)
