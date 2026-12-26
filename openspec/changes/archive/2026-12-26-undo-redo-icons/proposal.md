# Proposal

## Why

The Undo/Redo toolbar buttons currently prefer the icon theme's
edit-undo/edit-redo icons and fall back to QStyle's plain back/forward
arrows. Environments without an icon theme (like the devcontainer) show
those plain arrows, which are easily confused with the CBS editor's In/Out
buttons. The usual curved-arrow symbols make the buttons unmistakable on
every platform.

## What Changes

- The Undo and Redo toolbar buttons display the usual curved-arrow
  symbols, rendered directly from the Unicode glyphs so they look the
  same everywhere, independent of the desktop icon theme.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `undo-redo`: the toolbar-buttons requirement gains a scenario for the
  usual symbols.
