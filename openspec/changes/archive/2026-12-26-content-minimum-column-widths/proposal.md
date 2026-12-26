# Proposal

## Why

Column widths are user-resizable and persisted, but nothing stops a column
from becoming narrower than its content: dragging a boundary left squeezes
the column until text is truncated, and widening one column squeezes the
last column (which absorbs the space) until it is unreadable. Users want
columns to keep a content-based minimum width, with overflow past the
window edge instead of undershooting it.

## What Changes

- Every column gets a minimum width derived from its content (translated
  header label and cell texts).
- Dragging a boundary never narrows a column below its minimum.
- The automatic layout (last column absorbs or yields space) never pushes
  the last column below its minimum either: when space runs out, the
  columns overflow past the window edge and the horizontal scrollbar
  appears instead.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: the "Tables use the full available width" requirement gains
  content-based minimum widths and overflow-instead-of-undershoot
  semantics.
