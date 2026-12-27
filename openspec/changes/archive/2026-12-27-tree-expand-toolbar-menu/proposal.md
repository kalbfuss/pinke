# Proposal

## Why

The tree toolbars (project overview and project detail) offer six expand/collapse
tools: Expand all, Collapse all, Expand, Collapse, and Expand to level…. The
single-node tools Expand and Collapse duplicate what the native disclosure
triangles already do on the selected row, and Expand to level… interrupts the
workflow with a modal QInputDialog that asks for a number. Users who want to
open the hierarchy to a given depth have to type a level instead of picking one.

## What Changes

- The toolbar actions **Expand** and **Collapse** are removed from both the
  project overview and the project detail toolbar (along with the now-unused
  `expand_selected`/`collapse_selected` screen methods and their glyphs).
- **Expand all** and **Collapse all** stay unchanged.
- **Expand to level…** no longer opens an input dialog. Clicking the tool
  opens a menu directly below the toolbar button; the menu lists every level
  present in the tree ("Level 1", "Level 2", … up to the tree's maximum
  depth) and choosing one expands the tree to exactly that level via the
  existing `expand_to_level(level)` logic.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-folders`: the "Expand and collapse a single folder" requirement is removed; the "Expand the folder hierarchy to a chosen level" requirement changes from a level-input dialog to a level-picker menu below the toolbar button.
- `line-item-estimation`: the "Expand and collapse a single entry node" requirement is removed; the "Expand the CBS hierarchy to a chosen level" requirement changes from a level-input dialog to a level-picker menu below the toolbar button.

## Impact

- `src/pinke/app.py`: toolbar action lists, `_rebuild_toolbar` (menu button for
  the level picker), removal of `_expand_to_level` dialog and the single-expand
  glyphs; new level-menu builder.
- `src/pinke/overview.py`, `src/pinke/project_detail.py`: remove the unused
  `expand_selected`/`collapse_selected` methods.
- `tests/`: toolbar label expectations, removal of the single-expand tests,
  new menu-based tests for the level picker.
- `src/pinke/locale/`: new msgid `Level {level}` for the menu entries (pot, de po, compiled mo).
- Specs `project-folders` and `line-item-estimation` updated via delta.
