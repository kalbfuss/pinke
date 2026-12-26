# line-item-estimation Specification

## Purpose

Lets users capture the cost-driving line items of a project — each with a description, quantity, and unit price — and computes the project total from them.

## Requirements

### Requirement: Add a line item with valid values
The system SHALL add a line item only when it has a non-empty description, a quantity greater than zero, a unit price of zero or more, and a CBS code matching an entry of the project's CBS template. Line items are captured in a modal Add item dialog opened from the toolbar of the project detail tab; the former input row below the line-item table is removed.

#### Scenario: Adding a valid line item
- **WHEN** the user fills the Add item dialog with a description, a positive quantity, a unit price, and a CBS code from the project's template, then confirms
- **THEN** the line item is added to the project with that code and shown in the project's line-item table

#### Scenario: Rejecting invalid values
- **WHEN** the user confirms the Add item dialog with an empty description, a quantity of zero or less, a negative unit price, or no CBS code
- **THEN** the line item is not added and an error message is shown in the dialog

#### Scenario: Rejecting a CBS code outside the template
- **WHEN** the user confirms the Add item dialog with a CBS code that is not an entry of the project's template
- **THEN** the line item is not added and an error message is shown in the dialog

### Requirement: Edit an existing line item
The system SHALL allow editing the description, quantity, unit price, and CBS code of an existing line item, subject to the same validity rules as adding. Editing SHALL happen in a modal dialog opened by double-clicking the line item's row in the project detail tab, prefilled with the item's current values.

#### Scenario: Editing a line item
- **WHEN** the user double-clicks a line-item row, changes its values to valid ones in the edit dialog, including a CBS code from the project's template, and confirms
- **THEN** the line item is updated and the project total reflects the new values

#### Scenario: Rejecting invalid edits
- **WHEN** the user confirms the edit dialog with an empty description, a quantity of zero or less, a negative unit price, or a CBS code outside the project's template
- **THEN** the line item is not changed and an error message is shown in the dialog

### Requirement: Remove a line item
The system SHALL remove a line item from the project when the user deletes it.

#### Scenario: Deleting a line item
- **WHEN** the user deletes a line item
- **THEN** the line item is removed from the project and the project total is recomputed without it

### Requirement: Compute the project total
The system SHALL display the project total as the sum of quantity × unit price over all line items, formatted as a currency amount with two decimal places.

#### Scenario: Total with several line items
- **WHEN** a project has line items of 2 × 50.00 and 3 × 10.50
- **THEN** the displayed project total is 131.50

#### Scenario: Total of an empty project
- **WHEN** a project has no line items
- **THEN** the displayed project total is 0.00

### Requirement: Show the CBS code with each line item
The system SHALL display the project's line items in a table widget (QTableWidget) with a header row and the columns CBS code, Description, Qty, Unit price, and Total; rows are selectable (whole-row selection, selected row highlighted), and the Delete action in the toolbar applies to the selected row; each line-item row displays its CBS code in the first column.

#### Scenario: Viewing line items with codes
- **WHEN** the project detail view shows line items that have CBS codes
- **THEN** each line-item row displays its CBS code in the table's CBS code column

#### Scenario: Line-item table with header
- **WHEN** the project detail view shows line items
- **THEN** the line items are shown as rows of a table widget under a header row with the columns CBS code, Description, Qty, Unit price, Total, and selecting a row plus Delete removes that row
