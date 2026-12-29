# Design

## Context

`menu-bar-actions-shortcuts` added an Actions menu that mirrors the active
tab's toolbar actions because toolbar and menus shared QAction objects.
With shortcuts now on the tab actions themselves, the menu duplicates the
toolbar without adding access — remove it.

## Decision

Delete `menu_actions` entirely (creation in `_build_menus`, rebuild lines in
`_build_toolbar`, `menus["Actions"]`, retranslate title, docstrings). Keep
everything else: the Edit menu with Undo/Redo and the active tab's shared
clipboard/delete actions, and all shortcuts. `_build_toolbar` still builds
`by_key` — now only to fill the Edit menu.

## Non-applicable qt-ui-design sections

Pure removal of a menu; no new widgets, layout, typography, color, or motion.
Keyboard access is unchanged (shortcuts + Edit menu + native menu navigation).
