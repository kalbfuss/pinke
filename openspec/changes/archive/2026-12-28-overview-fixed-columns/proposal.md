# Proposal

## Why

The project overview (projects table) still has the gear button that opens
the ColumnsDialog to configure the visible columns and their order. The user
wants that configuration UI removed: the visible columns are fixed to Name,
Sponsor, Project manager, and Total. Column widths stay content-fitted
(content plus the spacing allowance to the neighboring columns),
user-adjustable by dragging header boundaries, and persisted per column.

## What Changes

- `ColumnConfig` (ui_columns.py) loses the whole configuration UI: no gear
  button, no `ColumnsDialog`, no order persistence, no movable header
  sections, no `columns/<key>Visible`/`...Order` settings (stored ones are
  ignored). Both call sites (overview, items tree) use the fixed visible set
  from `default_visible`. `DEFAULT_OVERVIEW_COLUMNS` becomes
  `("name", "sponsor", "manager", "total")` — CBS and Location are always
  hidden in the overview.
- The overview switches to content-fit widths (`stretch_last=False`, like the
  items tree): every column is content plus the spacing allowance, every
  column is draggable and persisted by key under `columns/overview`.
- `ColumnsDialog` is deleted from dialogs.py (no longer used anywhere).
- i18n: the msgids "Columns" and "Configure columns" become unused —
  pybabel extract/update, purge the obsolete entries from the German catalog,
  recompile both domains.
- Specs: project-management — "Configure the overview columns" and "Reorder
  the overview columns" removed, replaced by "Fixed columns of the project
  overview"; "List all projects" updated. app-shell — the full-width
  requirement's exemption extended to the project overview. line-item-estimation
  — the fixed-columns requirement's parenthetical about the overview
  updated.
- Tests: the overview dialog/reorder tests are replaced by fixed-column
  and width tests; the width drag/persist tests stay.

## Capabilities

### Modified Capabilities
- `project-management`: the overview's visible columns are fixed (Name,
  Sponsor, Project manager, Total), no configuration UI, content-fitted persisted
  widths.
- `app-shell`: the project overview is exempt from the stretch-last-column
  full-width layout like the line-item table.
- `line-item-estimation`: cross-reference fix only.

## Impact

- `src/pinke/ui_columns.py` (ColumnConfig slimmed to fixed columns + widths)
- `src/pinke/dialogs.py` (ColumnsDialog removed)
- `src/pinke/overview.py`, `src/pinke/project_detail.py` (call sites)
- `src/pinke/locale/**` (obsolete msgids purged, .mo recompiled)
- `openspec/specs/project-management/spec.md`, `openspec/specs/app-shell/spec.md`, `openspec/specs/line-item-estimation/spec.md`
- `tests/test_overview.py`, `tests/test_project_detail.py`
