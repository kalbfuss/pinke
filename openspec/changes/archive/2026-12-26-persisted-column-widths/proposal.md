# Proposal

## Why

All tables currently stretch their columns to the full view width, and
users cannot adjust them: a narrow CBS-code column or a wide description
column stays as Qt distributes it. Users want to drag column boundaries
in the header and keep their layout across restarts.

## What Changes

- Every table's header becomes user-resizable: dragging a column boundary
  adjusts the column width.
- Adjusted widths are persisted per table (QSettings, like the window
  geometry) and restored on the next start.
- Tables without saved widths keep today's full-width stretch behavior;
  with saved widths the last column absorbs any remaining space, so tables
  still fill the view width.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: the "Tables use the full available width" requirement gains
  user-resizable, persisted column widths.
