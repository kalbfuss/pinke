# project-management Delta

## MODIFIED Requirements

### Requirement: List all projects
The system SHALL show every stored project in the project overview as a
tree widget (QTreeWidget) with a header row, listing each project by name
inside its folder hierarchy (top-level projects at the root), with
whole-row selection. The tree SHALL offer the columns Name, CBS, Sponsor,
Project manager, Location, and Total; the visible columns SHALL be
configurable per the "Configure the overview columns" requirement, with
Name, Sponsor, Project manager, Location, and Total visible by default.

#### Scenario: Viewing the project list
- **WHEN** the project overview tab is displayed with the default configuration
- **THEN** every stored project is listed by name in the tree under the headers Name, Sponsor, Project manager, Location, and Total, nested inside its folder

#### Scenario: Selecting a project row
- **WHEN** the user clicks a project's row in the overview tree
- **THEN** the whole row is selected (highlighted) and the toolbar actions apply to it

## ADDED Requirements

### Requirement: Configure the overview columns
The system SHALL let users choose which overview columns are visible via a
dialog opened from a button at the right end of the tree's header row. The
Name column SHALL always be visible and SHALL NOT be hideable. The chosen
columns SHALL be persisted in the preferences and restored on the next
start; hiding the sorted column SHALL reset the sorting to the manual order.

#### Scenario: Opening the column dialog
- **WHEN** the user clicks the gear button at the right end of the header row
- **THEN** a dialog lists every column with a checkbox, Name checked and disabled

#### Scenario: Hiding and showing columns
- **WHEN** the user unchecks a column and accepts the dialog
- **THEN** the column disappears from the overview immediately and the choice is stored in the preferences

#### Scenario: Name stays visible
- **WHEN** the stored configuration does not contain the Name column
- **THEN** the Name column is still shown as the first column

#### Scenario: Configuration survives a restart
- **WHEN** the user restarts the application after changing the visible columns
- **THEN** the overview shows the configured columns

#### Scenario: Hiding the sorted column
- **WHEN** the user hides the column the overview is currently sorted by
- **THEN** the sorting resets to the manual order
