# Spec Delta

## MODIFIED Requirements

### Requirement: Create a project with a non-empty name
The system SHALL allow creating a new project with a non-empty name and a CBS template (defaulting to the built-in SIA BKP template) via a modal Add project dialog opened from the toolbar or the File menu, and SHALL reject an empty name.

#### Scenario: Creating a project successfully
- **WHEN** the user enters a non-empty project name in the Add project dialog and confirms creation
- **THEN** the project is created with the built-in SIA BKP template, stored, and appears in the project list

#### Scenario: Creating a project with another CBS template
- **WHEN** the user enters a non-empty project name, picks a different template in the Add project dialog, and confirms creation
- **THEN** the project is created with that template, stored, and appears in the project list

#### Scenario: Rejecting an empty name
- **WHEN** the user confirms the Add project dialog with an empty name
- **THEN** no project is created and an error message is shown in the dialog

### Requirement: List all projects
The system SHALL show every stored project in the project overview as a table widget (QTableWidget) with a header row, listing each project by name, with whole-row selection.

#### Scenario: Viewing the project list
- **WHEN** the project overview tab is displayed
- **THEN** every stored project is listed by name in the table

#### Scenario: Selecting a project row
- **WHEN** the user clicks a project's row in the overview table
- **THEN** the whole row is selected (highlighted) and the toolbar actions apply to it

### Requirement: Open a project
The system SHALL open the detail view of a project in its own tab when the user double-clicks the project's row in the project overview table.

#### Scenario: Selecting a project
- **WHEN** the user double-clicks a project row in the overview table
- **THEN** the project's detail tab is opened (or focused if already open) and shows the project name, its CBS template, and its line items

### Requirement: Delete a project with its line items
The system SHALL delete a project only after user confirmation, removing its line items as well; the Delete toolbar action applies to the selected row of the project overview table.

#### Scenario: Confirming deletion
- **WHEN** the user selects a project row, activates Delete, and confirms the deletion
- **THEN** the project and all of its line items are permanently removed and no longer listed

#### Scenario: Cancelling deletion
- **WHEN** the user cancels the deletion confirmation
- **THEN** the project and its line items remain unchanged
