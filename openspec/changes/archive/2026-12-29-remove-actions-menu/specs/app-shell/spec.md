# app-shell Delta

## MODIFIED Requirements

### Requirement: Edit menu with the usual entries
The system SHALL show an Edit menu between File and CBS listing Undo, Redo, a separator, then Cut, Copy, Paste, Duplicate, and Delete. The clipboard/delete entries SHALL be the active tab's own toolbar actions when the tab provides them (so the menu shows their shortcuts) and disabled otherwise. The toolbar and the Edit menu SHALL share the same QAction objects for those entries, so every action appears with one consistent text, icon, and shortcut.

#### Scenario: Edit menu shows the clipboard entries for the CBS editor
- **WHEN** a CBS editor tab is active
- **THEN** the Edit menu shows Undo, Redo, Cut, Copy, Paste, Duplicate, Delete, and the clipboard entries are the same actions as in the CBS editor toolbar

#### Scenario: Edit menu disables entries the active tab does not provide
- **WHEN** a project detail tab is active (it has no copy/cut/paste/duplicate)
- **THEN** the Edit menu still lists Cut, Copy, Paste, and Duplicate, disabled
