# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Edit line items in a detail panel
The system SHALL show an editable line-item detail panel beside the items
tree, oriented at the project detail panel: a CBS code picker whose dropdown
opens with a search field at its top edge, fields Details, Qty, and Unit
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

## ADDED Requirements

### Requirement: Show the item's CBS code in the picker field
When the line-item panel opens for an existing line item, the CBS code picker
field SHALL display that item's CBS code (code and title), even when the code
is not part of the currently shown dropdown level. The field SHALL be empty
only for new entries.

#### Scenario: Existing item's code is shown in the picker field
- **WHEN** the panel opens for a line item whose CBS code is assigned
- **THEN** the CBS code picker field displays that code (code and title)

#### Scenario: New entry's picker field is empty
- **WHEN** the user activates Add item
- **THEN** the CBS code picker field is empty until a code is picked

#### Scenario: Saving a new entry without a code fails
- **WHEN** the user saves a new line item without picking a CBS code
- **THEN** nothing is stored and an error message says the CBS code must not be empty

## MODIFIED Requirements

### Requirement: Drill down the CBS code picker level by level
The line-item panel's CBS code picker SHALL offer only lowest-level entries
of the project's CBS template as selectable codes. The picker field SHALL
display the selected code independently of the shown level. When the
picker's dropdown is opened, only the first-level entries SHALL be listed;
clicking an entry with children SHALL open the next level below that entry
and keep the dropdown open; clicking a lowest-level entry SHALL select its
code.

#### Scenario: Dropdown opens at the first level
- **WHEN** the user opens the CBS code picker's dropdown
- **THEN** only the first-level entries of the project's CBS template are listed

#### Scenario: Clicking an entry opens the next level
- **WHEN** the user clicks an entry with children in the CBS code picker's dropdown
- **THEN** the dropdown shows that entry's children (the next level) and stays open

#### Scenario: Clicking a lowest-level entry selects its code
- **WHEN** the user clicks a lowest-level entry in the CBS code picker's dropdown
- **THEN** the entry's code is selected, the field shows it, and the dropdown closes
