# line-item-estimation Specification

## Purpose

Lets users capture the cost-driving line items of a project — each with a description, quantity, and unit price — and computes the project total from them.

## Requirements

### Requirement: Add a line item with valid values
The system SHALL add a line item only when it has a quantity greater than
zero, a unit price of zero or more, and a CBS code matching an entry of the
project's CBS template; the Details text SHALL be optional. Line items are
captured in the detail panel beside the items table, opened in create mode
by the Add item toolbar action.

#### Scenario: Adding a valid line item
- **WHEN** the user fills the detail panel with an optional Details text, a positive quantity, a unit price, and a CBS code from the project's template, then activates Save
- **THEN** the line item is added to the project with that code and shown in the project's line-item table

#### Scenario: Adding without Details
- **WHEN** the user saves the detail panel with an empty Details text but otherwise valid values
- **THEN** the line item is added with an empty Details text

#### Scenario: Rejecting invalid values
- **WHEN** the user activates Save with a quantity of zero or less, a negative unit price, or no CBS code
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Rejecting a CBS code outside the template
- **WHEN** the user activates Save with a CBS code that is not an entry of the project's template
- **THEN** the line item is not added and an error message is shown in the panel

### Requirement: Edit an existing line item
The system SHALL allow editing the Details text, quantity, unit price, and
CBS code of an existing line item, subject to the same validity rules as
adding. Selecting a line item's row SHALL open the detail panel beside the
items table in edit mode, prefilled with the item's current values.

#### Scenario: Editing a line item
- **WHEN** the user selects a line-item row, changes its values to valid ones in the detail panel, and activates Save
- **THEN** the line item is updated and the project total reflects the new values

#### Scenario: Rejecting invalid edits
- **WHEN** the user activates Save with a quantity of zero or less, a negative unit price, or a CBS code outside the project's template
- **THEN** the line item is not changed and an error message is shown in the panel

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
The system SHALL display the project's line items in a table widget
(QTableWidget) with a header row and the columns CBS code, Description (the
CBS entry's description from the project's template), Details, Qty, Unit
price, and Total; rows are selectable (whole-row selection, selected row
highlighted), and the Delete action in the toolbar applies to the selected
row; each line-item row displays its CBS code in the first column.

#### Scenario: Viewing line items with codes
- **WHEN** the project detail view shows line items that have CBS codes
- **THEN** each line-item row displays its CBS code in the first column and its CBS entry's description in the Description column

#### Scenario: Line-item table with header
- **WHEN** the project detail view shows line items
- **THEN** the line items are shown as rows of a table widget under a header row with the columns CBS code, Description, Details, Qty, Unit price, Total, and selecting a row plus Delete removes that row

### Requirement: Edit line items in a detail panel
The system SHALL show an editable line-item detail panel beside the items
table, oriented at the project detail panel: it SHALL offer the fields CBS
code, Details, Qty, and Unit price, Save and Delete buttons, a close symbol
in its top-right corner, and a user-adjustable width that SHALL be
persisted. The panel SHALL support a create mode (Add item action) and an
edit mode (row selection), and SHALL replace the former modal line-item
dialog.

#### Scenario: Selecting a row opens the panel
- **WHEN** the user selects a line-item row
- **THEN** the detail panel shows that item's values in editable fields

#### Scenario: Closing the panel
- **WHEN** the user activates the close symbol
- **THEN** the panel is hidden and the table remains usable

#### Scenario: Panel width persists
- **WHEN** the user drags the panel's left edge to a new width and restarts the application
- **THEN** the panel reopens at the adjusted width

### Requirement: Configure the line-item table columns
The system SHALL let users choose the visible columns and their order in
the items table via the Columns dialog opened from a gear button at the
header's right end, oriented at the project overview's column
configuration. The CBS code column SHALL always be visible and first. The
configuration SHALL be persisted in the preferences and restored on the
next start.

#### Scenario: Hiding and reordering columns
- **WHEN** the user unchecks a column or moves a row in the Columns dialog and accepts
- **THEN** the items table shows the chosen columns in the chosen order and the configuration is stored

#### Scenario: CBS code stays first
- **WHEN** the stored configuration does not contain the CBS code column or places it elsewhere
- **THEN** the CBS code column is still shown as the first column
