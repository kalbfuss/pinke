# line-item-estimation Specification

## Purpose

Lets users capture the cost-driving line items of a project — each with a description, quantity, and unit price — and computes the project total from them.

## Requirements

### Requirement: Add a line item with valid values
The system SHALL add a line item only when it has a quantity greater than
zero, a unit price of zero or more, and a CBS code matching a lowest-level
(childless) entry of the project's CBS template; the Details text SHALL be
optional. Line items are captured in the detail panel beside the items
tree, opened in create mode by the Add item toolbar action.

#### Scenario: Adding a valid line item
- **WHEN** the user fills the detail panel with an optional Details text, a positive quantity, a unit price, and the CBS code of a lowest-level entry from the project's template, then activates Save
- **THEN** the line item is added to the project with that code and shown in the project's line-item tree

#### Scenario: Adding without Details
- **WHEN** the user saves the detail panel with an empty Details text but otherwise valid values
- **THEN** the line item is added with an empty Details text

#### Scenario: Rejecting invalid values
- **WHEN** the user activates Save with a quantity of zero or less, a negative unit price, or no CBS code
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Rejecting a CBS code outside the template
- **WHEN** the user activates Save with a CBS code that is not an entry of the project's template
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Rejecting a CBS code of a higher level
- **WHEN** the user activates Save with a CBS code that belongs to an entry which has child entries
- **THEN** the line item is not added and an error message is shown in the panel

### Requirement: Edit an existing line item
The system SHALL allow editing the Details text, quantity, unit price, and
CBS code of an existing line item, subject to the same validity rules as
adding, including the lowest-level CBS code rule. Selecting a line item's
row SHALL open the detail panel beside the items tree in edit mode,
prefilled with the item's current values.

#### Scenario: Editing a line item
- **WHEN** the user selects a line-item row, changes its values to valid ones in the detail panel, and activates Save
- **THEN** the line item is updated and the project total reflects the new values

#### Scenario: Rejecting invalid edits
- **WHEN** the user activates Save with a quantity of zero or less, a negative unit price, or a CBS code outside the project's template or of a higher level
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
The system SHALL display the project's line items in a hierarchical tree
widget (QTreeWidget) with a header row and the columns CBS code,
Description, Details, Qty, Unit price, and Total; rows are selectable
(whole-row selection, selected row highlighted), and the Delete action in
the toolbar applies to the selected line-item row.

#### Scenario: Viewing line items with codes
- **WHEN** the project detail view shows line items that have CBS codes
- **THEN** each line-item row displays its (possibly numbered) CBS code in the first column below its CBS entry in the tree

#### Scenario: Line-item table with header
- **WHEN** the project detail view shows line items
- **THEN** the line items are shown as rows of a tree widget under a header row with the columns CBS code, Description, Details, Qty, Unit price, Total, and selecting a row plus Delete removes that row

### Requirement: Edit line items in a detail panel
The system SHALL show an editable line-item detail panel beside the items
tree, oriented at the project detail panel: fields CBS code, Details,
Qty, and Unit price, Save and Delete buttons, a close symbol in its
top-right corner, and a user-adjustable persisted width. The CBS code
picker SHALL offer only lowest-level entries of the project's template.
The panel SHALL support a create mode (Add item action) and an edit mode
(row selection), and SHALL replace the former modal line-item dialog.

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

### Requirement: Show line items in a hierarchical CBS view
The system SHALL display the project's line items in a hierarchy of the
template's CBS entries: the tree SHALL show every entry whose subtree
contains at least one line item plus all of its ancestor entries. Each
entry row SHALL show the entry's code, its localized title, and the
aggregated Total of all line items in its subtree. Each line item SHALL
appear as a child row of its entry.

#### Scenario: Aggregated higher levels
- **WHEN** a project has line items assigned to leaf entries below a common parent entry
- **THEN** the parent entry's row shows the sum of those line items' totals in the Total column

#### Scenario: Only costed entries and their parents shown
- **WHEN** the template contains entries without any costs in their subtree
- **THEN** those entries are not shown in the tree

#### Scenario: Entry row columns
- **WHEN** an entry row is shown in the tree
- **THEN** only the CBS code, the Description (entry title), and the aggregated Total columns carry content; Details, Qty, and Unit price stay empty

### Requirement: Number and mark line items in the CBS hierarchy
When an entry has several line items, their displayed codes SHALL be
numbered `<code>.1`, `<code>.2`, ... in storage order; a single line item
SHALL show the plain code. Toolbar buttons SHALL expand or collapse all
entry nodes, with the state kept for the session. A legacy line item
whose CBS code belongs to an entry with children SHALL be shown at that
entry's node and marked with a warning icon.

#### Scenario: Numbering duplicate codes
- **WHEN** an entry has two line items assigned to its code
- **THEN** the line-item rows display the codes `<code>.1` and `<code>.2`

#### Scenario: Single item keeps the plain code
- **WHEN** an entry has exactly one line item
- **THEN** the line-item row displays the plain CBS code without a number

#### Scenario: Expand and collapse all
- **WHEN** the user activates the Collapse all toolbar button
- **THEN** all entry nodes are collapsed; activating Expand all expands them again

#### Scenario: Legacy higher-level code marked
- **WHEN** a stored line item has a CBS code of an entry with children
- **THEN** the line-item row is shown at that entry's node and marked with a warning icon

### Requirement: Expand and collapse a single entry node
The project detail cost tree SHALL offer Expand and Collapse toolbar
actions that expand or collapse only the selected entry node. A selected
line-item row or an empty selection leaves the tree unchanged.

#### Scenario: Expand the selected entry
- **WHEN** the user selects a collapsed entry row with children and triggers Expand
- **THEN** only that entry's children become visible and all other nodes keep their expansion state

#### Scenario: Collapse the selected entry
- **WHEN** the user selects an expanded entry row and triggers Collapse
- **THEN** only that entry's children are hidden and the entry row stays visible

#### Scenario: No expandable selection
- **WHEN** a line-item row is selected or no row is selected and the user triggers Expand or Collapse
- **THEN** the tree does not change

### Requirement: Expand the CBS hierarchy to a chosen level
The project detail cost tree SHALL offer an Expand-to-level toolbar action
that asks for a 1-based level (top-level entries are level 1) and then
shows exactly the rows up to that level, keeping the expansion state for
the session.

#### Scenario: Show the first two levels
- **WHEN** the user chooses level 2
- **THEN** all entry and line-item rows up to level 2 are visible and deeper nodes are collapsed

#### Scenario: Show only the top level
- **WHEN** the user chooses level 1
- **THEN** only the top-level entry rows are visible

#### Scenario: Choose a level beyond the tree depth
- **WHEN** the user chooses a level deeper than the deepest entry
- **THEN** all nodes are expanded

#### Scenario: Cancel the level picker
- **WHEN** the user cancels the level picker dialog
- **THEN** the tree does not change
