# project-management Specification

## Purpose

Lets users manage cost-estimation projects: creating, listing, opening, and deleting the projects whose costs the application estimates.

## Requirements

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
The system SHALL show every stored project in the project overview as a table widget (QTableWidget) with a header row and the columns Project, CBS, and Total, listing each project by name, with whole-row selection.

#### Scenario: Viewing the project list
- **WHEN** the project overview tab is displayed
- **THEN** every stored project is listed by name in the table under the headers Project, CBS, and Total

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

### Requirement: Show the total cost per project in the overview
The system SHALL display each project's total cost in a "Total" column of the project overview table, formatted as a currency amount with two decimal places, and SHALL show updated totals whenever the overview tab is displayed.

#### Scenario: Project with line items
- **WHEN** the project overview is displayed and a project has line items of 2 x 50.00 and 3 x 10.50
- **THEN** the project's row shows 131.50 in the Total column

#### Scenario: Project without line items
- **WHEN** the project overview is displayed and a project has no line items
- **THEN** the project's row shows 0.00 in the Total column

#### Scenario: Totals update after edits
- **WHEN** the user changes line items in a project tab and switches back to the project overview tab
- **THEN** the Total column shows the updated totals
