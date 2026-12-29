# app-shell Delta

## ADDED Requirements

### Requirement: Menu bar mirrors the active tab's toolbar actions
The system SHALL show, next to the File/CBS/Help menus, an Actions menu that lists the active tab's toolbar actions (same labels and icons, rebuilt on every tab change) plus Undo and Redo after a separator, and an Edit menu with the usual entries: Undo, Redo, a separator, then Cut, Copy, Paste, Duplicate, and Delete. The clipboard/delete entries of the Edit menu SHALL be the active tab's own actions when the tab provides them (so the menu shows their shortcuts) and disabled otherwise. The toolbar and the menus SHALL share the same QAction objects, so every action appears with one consistent text, icon, and shortcut.

#### Scenario: Actions menu mirrors the toolbar of the active tab
- **WHEN** a tab is active
- **THEN** the Actions menu contains exactly that tab's toolbar actions (plus Undo/Redo after a separator) with the same texts and icons

#### Scenario: Edit menu shows the clipboard entries for the CBS editor
- **WHEN** a CBS editor tab is active
- **THEN** the Edit menu shows Undo, Redo, Cut, Copy, Paste, Duplicate, Delete, and the clipboard entries are the same actions as in the CBS editor toolbar

#### Scenario: Edit menu disables entries the active tab does not provide
- **WHEN** a project detail tab is active (it has no copy/cut/paste/duplicate)
- **THEN** the Edit menu still lists Cut, Copy, Paste, and Duplicate, disabled

### Requirement: Windows-typical keyboard shortcuts
The system SHALL assign the Windows-typical keyboard shortcuts to the menu and toolbar actions: New project Ctrl+N, Preferences… Ctrl+,, Quit Ctrl+Q, About F1, Undo Ctrl+Z, Redo Ctrl+Y (and Ctrl+Shift+Z), Cut Ctrl+X, Copy Ctrl+C, Paste Ctrl+V, Duplicate Ctrl+D, Delete Del, Rename F2, Open Ctrl+O, New (template) Ctrl+Shift+N, and Up/Down/In/Out Alt+Up/Alt+Down/Alt+Right/Alt+Left. Each shortcut SHALL be owned by exactly one action (no ambiguous shortcuts), and the shortcuts SHALL be shown in the menus.

#### Scenario: File menu shortcuts
- **WHEN** the menu bar is shown
- **THEN** File lists New project with Ctrl+N, Preferences… with Ctrl+,, and Quit with Ctrl+Q, and Help lists About with F1

#### Scenario: Edit menu shortcuts
- **WHEN** a tab with clipboard actions is active
- **THEN** the Edit menu lists Cut Ctrl+X, Copy Ctrl+C, Paste Ctrl+V, Duplicate Ctrl+D, Delete Del, and Undo Ctrl+Z / Redo Ctrl+Y

#### Scenario: Triggering a menu entry runs the toolbar action
- **WHEN** the user activates an entry of the Actions or Edit menu
- **THEN** the same handler runs as when the corresponding toolbar button is clicked
