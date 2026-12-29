# Proposal

## Why

The menu bar currently offers only File (New project, Preferences…, Quit),
CBS, and Help, while the actual tools live only in the icon toolbar. Keyboard
users have no menu access to the tab actions (Add, Delete, Copy, Cut, Paste,
Duplicate, expand/collapse, …) and most actions have no shortcut at all —
only Undo/Redo have one. Windows users expect the menu bar to mirror the
toolbar and the usual entries (Undo/Redo, Cut/Copy/Paste, Delete) with the
familiar shortcuts (Ctrl+N, Ctrl+Q, Ctrl+Z/Y, Ctrl+X/C/V, Ctrl+D, Del, F2, F1).

## What Changes

- `app.py` MainWindow menu bar gains two menus: **Edit** (Undo, Redo, separator,
  Cut, Copy, Paste, Duplicate, Delete) and **Actions** (the active tab's toolbar
  actions, rebuilt on every tab change exactly like the toolbar, plus
  Undo/Redo after a separator). The same QAction objects are shared between
  toolbar and menus, so each shortcut has exactly one owner.
- Each toolbar action gets a stable key and Windows-typical shortcuts:
  Cut Ctrl+X, Copy Ctrl+C, Paste Ctrl+V, Duplicate Ctrl+D, Delete Del,
  Rename F2, Open Ctrl+O, New (template) Ctrl+Shift+N, Up/Down Alt+Up/Alt+Down,
  In/Out Alt+Right/Alt+Left; File: New project Ctrl+N, Preferences… Ctrl+,,
  Quit Ctrl+Q; Help: About F1. Expand/collapse tools get no shortcut (no
  Windows convention exists for them).
- Edit-menu clipboard/delete entries reuse the active tab's action when it has
  one (shared object, shortcut shown in the menu) and are disabled otherwise.
- Spec: app-shell gains requirements for the menu bar mirroring the toolbar
  and for the Windows-typical shortcuts.
- Tests: test_main_window.py — menu titles (incl. German), Actions menu mirrors
  the toolbar actions, Edit menu entries and their enabled state per tab,
  shortcut assignments, and that triggering a menu entry runs the same
  handler as the toolbar.
- i18n: one new msgid ("Edit" → "Bearbeiten"); all action labels already exist.

## Capabilities

### Modified Capabilities
- `app-shell`: the menu bar mirrors the active tab's toolbar actions and offers
  the usual entries with Windows-typical keyboard shortcuts.

## Impact

- `src/pinke/app.py` (menus, shared actions, shortcuts)
- `openspec/specs/app-shell/spec.md`
- `src/pinke/locale/` (pot, de catalog, mo)
- `tests/test_main_window.py`
