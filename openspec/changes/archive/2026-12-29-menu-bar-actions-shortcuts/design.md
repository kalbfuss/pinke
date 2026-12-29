# Design

## Context

`MainWindow` has a native menu bar (File/CBS/Help) and one icon toolbar that
is rebuilt per active tab (`_build_toolbar`), followed by the persistent
Undo/Redo actions. Only Undo/Redo have shortcuts today. Toolbar actions are
created fresh as `(label, icon, handler)` tuples in `_toolbar_actions` and
added via `toolbar.addAction(icon, label)`.

## Decision

- Introduce an `ActionSpec` (key, label, icon, handler, shortcuts) per toolbar
  entry. `_build_toolbar` creates one `QAction` per spec and adds the *same*
  object to the toolbar and to a new **Actions** menu, so texts, icons, and
  shortcuts stay in sync and every shortcut has exactly one owner (Qt would
  otherwise report ambiguous shortcuts). The menu is rebuilt together with
  the toolbar on every tab change and retranslate.
- A new **Edit** menu (between File and Actions) holds the usual entries:
  Undo, Redo, separator, Cut, Copy, Paste, Duplicate, Delete. The clipboard
  and delete entries are the active tab's shared actions when the tab
  provides them (overview and CBS editor do); otherwise a disabled placeholder
  with the standard label is shown, as in typical Windows apps.
- Menu order: File, Edit, Actions, CBS, Help. `self.menus` gains the "Edit"
  and "Actions" keys so existing test helpers keep working.
- Shortcuts (Windows-typical, `QKeySequence` standard keys where they exist):
  New project Ctrl+N, Preferences… Ctrl+,, Quit Ctrl+Q, About F1,
  Cut/Copy/Paste Ctrl+X/C/V, Duplicate Ctrl+D, Delete Del, Rename F2,
  Open Ctrl+O, New template Ctrl+Shift+N, Up/Down/In/Out Alt+arrows.
  Expand/collapse/expand-to-level and the Add actions get no shortcut (no
  Windows convention; Ctrl+N stays owned by File > New project).
- "Expand to level…" keeps its level-picker submenu; in the Actions menu the
  same `QMenu` makes the entry a submenu, in the toolbar the button keeps
  InstantPopup.

## Non-applicable qt-ui-design sections

Desktop app, existing uistyle tokens, gettext locales, mouse+keyboard. This
change adds native menus/shortcuts only — no new widgets, layout, typography,
color, or motion, so those sections do not apply. Keyboard navigation (§1.3)
is served by the native menu bar itself (mnemonics via Qt's automatic
& handling, arrow-key menu navigation, shortcuts shown right-aligned in
menus). Text expansion is handled because menu entries size to their text.
