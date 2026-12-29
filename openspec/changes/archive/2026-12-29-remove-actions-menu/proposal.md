# Proposal

## Why

The Actions menu added in `menu-bar-actions-shortcuts` duplicates the toolbar
visually and adds a fifth menu without adding reachability — the tab actions
are already one click away in the toolbar and now carry shortcuts. The menu
bar should stay lean: File, Edit, CBS, Help.

## What Changes

- `app.py`: remove the Actions menu (`menu_actions`), its rebuild in
  `_build_toolbar`, its `menus` entry, and its retranslate title. The Edit
  menu (Undo/Redo + the active tab's Cut/Copy/Paste/Duplicate/Delete, shared
  QActions) and all Windows-typical shortcuts stay unchanged; the tab
  actions remain in the toolbar with their shortcuts in the tooltips.
- Spec: app-shell — the "Menu bar mirrors the active tab's toolbar actions"
  requirement becomes "Edit menu with the usual entries"; the Actions-mirror
  scenario is dropped, the two Edit scenarios stay.
- Tests: test_main_window.py — the Actions-mirror test becomes a
  "no Actions menu, toolbar keeps the tab actions" test; shortcut and
  shared-action tests now use the toolbar/Edit menu.

## Capabilities

### Modified Capabilities
- `app-shell`: no Actions menu; the Edit menu keeps the usual entries.

## Impact

- `src/pinke/app.py`
- `openspec/specs/app-shell/spec.md`
- `tests/test_main_window.py`
