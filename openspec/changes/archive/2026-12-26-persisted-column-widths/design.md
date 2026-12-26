# Design

## Context

`make_table` sets every header to `QHeaderView.Stretch`, so columns fill
the view width and cannot be resized by the user. Four tables exist:
project overview, line items, CBS templates, CBS entries. Window geometry
is already persisted via QSettings on close; the undo/redo design
explicitly excludes UI state (selection, geometry) from undo. Project
detail and CBS entry screens are constructed per opened tab, so their
tables are recreated often.

## Goals / Non-Goals

**Goals:** draggable column boundaries on every table; per-table persisted
widths restored across restarts; unchanged first-run appearance (full-width
stretch); no interference with sorting, alignment, or retranslation.

**Non-Goals:** no per-user multiple width presets, no reset-to-default
action, no live width sync between two open tabs of the same table type,
no undo/redo integration (UI state, not data).

## Decisions

### 1. A `ColumnWidths` helper per table
New QObject helper in `app.py` (sibling of `TableSort`), constructed in
each screen with the table, the window's QSettings, and a stable key
(`overview`, `project-items`, `cbs-templates`, `cbs-entries`; settings key
`columns/<key>`). `make_table` loses its fixed Stretch mode; the helper
owns the resize mode.

### 2. Capture-on-first-layout preserves today's look
Without saved widths the header stays in Stretch mode; on its first
layout resize the current sizes are captured and the header switches to
Interactive with `setStretchLastSection(True)`. First run looks exactly
as today; afterwards the user can drag. With saved widths the header
switches to Interactive immediately and applies them.

### 3. Only non-last columns are persisted
With a stretched last section the last column's width is derived from the
viewport, so only columns 0..n-2 are saved and restored. This also prevents
window resizes (which stretch the last column) from clobbering saved
widths: a stretch-induced `sectionResized` rewrites the same non-last
values. Saved lists are validated (count, positive ints) and ignored when
stale, e.g. after a header change.

### 4. Save on every user resize
`sectionResized` persists immediately (without `sync()`; the existing
closeEvent sync flushes). Applying saved/captured widths is guarded so it
never triggers a save.

## Risks / Trade-offs

- [Risk] Capture timing: the first header resize must carry the final
  layout width, otherwise defaults are captured too narrow → Mitigation:
  verified offscreen in tests; the capture only runs once.
- [Trade-off] Two open tabs of the same table type share the settings key
  but do not live-update each other's widths.
- [Trade-off] Dragging the last column's left boundary resizes the
  second-to-last column (standard Qt stretch-last behavior); the last
  column itself absorbs the remainder.
