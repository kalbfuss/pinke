# Proposal

## Why

The cost-summary toolbar's two actions carry generic or crude icons:
the Copy action uses the same two-pages symbol as every other Copy
action in the app, although it transfers the pivot table to Excel and
LibreOffice Calc; the Refresh action uses a thick arc with a crude
two-line arrowhead whose orientation reads incorrectly.

## What Changes

- The cost-summary Copy action gets a dedicated icon: a 3x3 table grid
  with a two-pages copy badge at the bottom right, signaling the
  spreadsheet target (user-approved mockup `variant-2-grid-badge`).
- The cost-summary Refresh action gets a redrawn circular-arrow icon:
  a slim 300-degree arc with a filled arrowhead on the upper-right arc
  end, aligned to the tangent and pointing clockwise (user-approved
  mockup `refresh-B-head-upper-right`).
- Both icons are drawn with QPainter like the existing icons (palette
  colors, no text, direction-neutral). All other actions keep their
  icons; labels, shortcuts, and behavior are unchanged.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-cost-summary`: the Copy requirement gains the table-grid
  icon with copy badge; a new requirement covers the Refresh action
  with its circular-arrow icon.

## Impact

- `src/pinke/ui_helpers.py` (new `make_table_copy_icon`, redrawn
  `make_refresh_icon`).
- `src/pinke/app.py` (summary Copy action icon).
- `openspec/specs/project-cost-summary/spec.md`.
