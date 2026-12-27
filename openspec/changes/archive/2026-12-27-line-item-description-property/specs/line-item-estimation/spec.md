# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Add a line item with valid values
The system SHALL add a line item only when it has a quantity greater than
zero, a unit price of any sign (a negative unit price is a credit /
Gutschrift), and a CBS code matching a lowest-level (childless) entry of
the project's CBS template; the Description text SHALL be optional. Line
items are captured in the detail panel beside the items tree, opened in
create mode by the Add item toolbar action.

#### Scenario: Adding a valid line item
- **WHEN** the user fills the detail panel with an optional Description text, a positive quantity, a unit price, and the CBS code of a lowest-level entry from the project's template, then activates Save
- **THEN** the line item is added to the project with that code and shown in the project's line-item tree

#### Scenario: Adding without Details
- **WHEN** the user saves the detail panel with an empty Description text but otherwise valid values
- **THEN** the line item is added with an empty Description text

#### Scenario: Rejecting invalid values
- **WHEN** the user activates Save with a quantity of zero or less or no CBS code
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Rejecting a CBS code outside the template
- **WHEN** the user activates Save with a CBS code that is not an entry of the project's template
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Rejecting a CBS code of a higher level
- **WHEN** the user activates Save with a CBS code that belongs to an entry which has child entries
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Entering a credit
- **WHEN** the user saves a line item with quantity 1 and unit price -50.00
- **THEN** the line item is stored with the negative unit price and its total is -50.00

### Requirement: Edit line items in a detail panel
The system SHALL show an editable line-item detail panel beside the items
tree, oriented at the project detail panel: a CBS code picker whose dropdown
opens with a search field at its top edge, fields Description, Qty, and Unit
price, Save and Delete buttons, a close symbol in its top-right corner, and
a user-adjustable persisted width. The panel SHALL support a create mode
(Add item action) and an edit mode (row selection).

#### Scenario: Selecting a row opens the panel
- **WHEN** the user selects a line-item row
- **THEN** the detail panel shows that item's values in editable fields

#### Scenario: Closing the panel
- **WHEN** the user activates the close symbol
- **THEN** the panel is hidden and the tree remains usable

#### Scenario: Panel width persists
- **WHEN** the user drags the panel's left edge to a new width and restarts the application
- **THEN** the panel reopens at the adjusted width

#### Scenario: Legacy code must be reassigned
- **WHEN** the user opens a legacy line item whose CBS code belongs to an entry with children in the panel and activates Save without changing the code
- **THEN** the line item is not changed and an error message asks for a lowest-level entry
