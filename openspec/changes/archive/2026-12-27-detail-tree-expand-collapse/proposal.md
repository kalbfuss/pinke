# Proposal

## Why

Both hierarchical trees (the project detail's CBS cost tree and the
overview's folder tree) only offer Expand-all and Collapse-all toolbar
buttons. Revealing or hiding a single node requires precise clicking on the
native disclosure triangles, and showing just the first few levels of a deep
hierarchy is not possible at all. The toolbar should offer the same
granularity as the trees themselves.

## What Changes

- Add an **Expand** toolbar action that expands only the selected folder
  (overview) or CBS entry (project detail) node; rows without children and
  an empty selection are ignored.
- Add a **Collapse** toolbar action that collapses only the selected node,
  with the same no-op rules.
- Add an **Expand to level…** toolbar action that opens a level picker
  dialog and then shows exactly the rows up to the chosen 1-based level
  (top-level rows are level 1): all nodes above that level are expanded,
  all nodes at or below it are collapsed. Level 1 therefore shows only the
  top level, and a level beyond the tree's depth expands everything.
- Apply all three actions to both hierarchical trees: the project detail
  cost tree and the project overview folder tree. The expansion state is
  kept for the session across refreshes, like the existing Expand-all and
  Collapse-all actions.
- The new actions follow the app-shell toolbar rule: icons with tooltips,
  each exactly once per active tab.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `line-item-estimation`: the CBS-hierarchy requirement gains the
  selected-node Expand/Collapse actions and the Expand-to-level action for
  the project detail cost tree.
- `project-folders`: the show-and-hide-folder-contents requirement gains
  the same selected-node and expand-to-level actions for the overview
  folder tree.

## Impact

- `src/pinke/app.py`: new toolbar actions per relevant tab, the level
  picker dialog (QInputDialog), new glyph icons.
- `src/pinke/project_detail.py` and `src/pinke/overview.py`: selected-node
  expand/collapse, expand-to-level, and maximum-level queries; expansion
  state kept in the existing `_collapsed` sets.
- `tests/test_project_detail.py`, `tests/test_overview.py`, and
  `tests/test_main_window.py`: new behavior and toolbar-composition tests.
- German translations in `src/pinke/locale/de/LC_MESSAGES/pinke.po` and
  recompiled `.mo` files for the new UI texts.
