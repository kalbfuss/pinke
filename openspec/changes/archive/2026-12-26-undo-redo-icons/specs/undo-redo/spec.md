# Spec Delta

## MODIFIED Requirements

### Requirement: Undo and redo buttons in the toolbar
The system SHALL show Undo and Redo buttons in the toolbar on every tab.
Each button SHALL be enabled exactly when an undo respectively redo step is
available. The shortcuts Ctrl+Z (undo) and Ctrl+Shift+Z or Ctrl+Y (redo)
SHALL trigger the same actions. After an undo or redo, all open views SHALL
refresh, and tabs whose project or template no longer exists SHALL close.

#### Scenario: Buttons are enabled exactly when steps exist
- **WHEN** no undo step is recorded
- **THEN** the Undo button is disabled; after a data change it is enabled

#### Scenario: Buttons appear on every tab
- **WHEN** the user switches between the overview, project, and CBS tabs
- **THEN** the toolbar shows the Undo and Redo buttons on each tab

#### Scenario: Keyboard shortcuts trigger undo and redo
- **WHEN** the user presses Ctrl+Z or Ctrl+Shift+Z
- **THEN** the same undo respectively redo action runs as with the buttons

#### Scenario: Views refresh and stale tabs close after undo
- **WHEN** the user undoes a change while project or template tabs are open
- **THEN** all open views show the restored data and tabs of deleted projects or templates are closed

#### Scenario: Buttons show the usual symbols
- **WHEN** the user looks at the toolbar
- **THEN** the Undo and Redo buttons display the usual curved-arrow symbols, independent of the desktop icon theme
