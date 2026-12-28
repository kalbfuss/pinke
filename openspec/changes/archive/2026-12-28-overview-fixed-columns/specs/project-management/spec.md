# project-management Delta

## MODIFIED Requirements

### Requirement: List all projects
The system SHALL show every stored project in the project overview as a
tree widget (QTreeWidget) with a header row, listing each project by name
inside its folder hierarchy (top-level projects at the root), with
whole-row selection. The tree SHALL offer the columns Name, CBS, Sponsor,
Project manager, Location, and Total; the visible columns are fixed to
Name, Sponsor, Project manager, and Total (see the fixed-columns
requirement), CBS and Location are always hidden.

#### Scenario: Viewing the project list
- **WHEN** the project overview tab is displayed
- **THEN** every stored project is listed by name in the tree under the headers Name, Sponsor, Project manager, and Total, nested inside its folder

#### Scenario: Selecting a project row
- **WHEN** the user clicks a project's row in the overview tree
- **THEN** the whole row is selected (highlighted) and the toolbar actions apply to it

## REMOVED Requirements

### Requirement: Configure the overview columns

### Requirement: Reorder the overview columns

## ADDED Requirements

### Requirement: Fixed columns of the project overview
The project overview SHALL show exactly the columns Name, Sponsor, Project
manager, and Total; the CBS and Location columns SHALL always be hidden.
There SHALL be no button, menu, or dialog to configure the visible columns
of the overview (no gear symbol in its header), and its column order SHALL
NOT be changeable (the header sections are not movable). A persisted column
configuration for the overview SHALL be ignored: the fixed columns are shown
regardless of stored settings. The columns SHALL be content-fitted (content
plus the spacing allowance to the neighboring columns), the user SHALL be
able to adjust every column's width by dragging its header boundary, and the
widths SHALL be persisted per column and restored on the next start.

#### Scenario: Fixed visible columns
- **WHEN** the project overview is shown
- **THEN** the columns Name, Sponsor, Project manager, and Total are visible and the CBS and Location columns are hidden

#### Scenario: No columns configuration UI
- **WHEN** the overview header is shown
- **THEN** it has no gear button, and no popup menu or dialog for column visibility can be opened from it

#### Scenario: Stored configuration is ignored
- **WHEN** a persisted column configuration exists for the overview
- **THEN** it is ignored without error and the overview shows the fixed columns

#### Scenario: Widths are content-fitted, adjustable, and persisted
- **WHEN** the user drags a column boundary of the overview
- **THEN** the column takes the dragged width (never below its content plus the spacing allowance) and the width is stored per column and restored on the next start
