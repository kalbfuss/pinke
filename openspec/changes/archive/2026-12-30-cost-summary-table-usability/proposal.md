# Proposal

## Why

The project cost-summary pivot stretches its last column to the window
width, offers no way to collapse phase column groups, and has no way to
move the table into a spreadsheet. Users analyzing costs in LibreOffice
Calc or Excel must retype the numbers, and wide windows waste space on
empty stretched columns.

## What Changes

- The summary tree's columns become content-fitted: every column sizes to
  its content (header label and cell texts) plus the shared spacing
  allowance to the neighboring columns, user drags stay honored and
  persisted, and the table may be narrower than the window (unused space
  stays empty at the right instead of stretching the last column). This
  matches the line-items table's column behavior.
- The phase group band above the header becomes interactive like the
  line-items tree's band: each phase span carries a boxed toggle button;
  clicking it collapses the phase to its Total column (detail columns are
  rebuilt away, not hidden) and clicking again restores them. Collapse
  state is session-only and resets when another project is opened.
- A Copy tool (toolbar action, Edit menu entry, Ctrl+C) copies the whole
  pivot table to the system clipboard in two formats: an HTML table (with
  the phase group header row as colspan cells) that pastes as cells into
  Excel and LibreOffice Calc, and a tab-separated plain-text fallback.
  Cell texts are copied as displayed.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-cost-summary`: three added requirements — content-fitted column
  widths, collapsible phase column groups, and copying the table to the
  clipboard for spreadsheets.

## Impact

- `src/pinke/cost_summary_screen.py` (content-fit widths, interactive
  band with phase collapse, `copy_table`).
- `src/pinke/app.py` (Copy action for the cost-summary tab).
- `tests/test_cost_summary_screen.py` (new behavior tests).
- `openspec/specs/project-cost-summary/spec.md` (three added requirements).
- No new user-visible strings (the action reuses the existing "Copy"
  msgid), no storage or model changes.
