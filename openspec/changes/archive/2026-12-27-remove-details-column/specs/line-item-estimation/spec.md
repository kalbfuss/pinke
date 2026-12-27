# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Show the CBS code with each line item
The system SHALL display the project's line items in a hierarchical tree
widget (QTreeWidget) with a header row and the columns CBS code,
Description, Qty, Unit price, and Total; rows are selectable
(whole-row selection, selected row highlighted), and the Delete action in
the toolbar applies to the selected line-item row.

#### Scenario: Viewing line items with codes
- **WHEN** the project detail view shows line items that have CBS codes
- **THEN** each line-item row displays its (possibly numbered) CBS code in the first column below its CBS entry in the tree

#### Scenario: Line-item table with header
- **WHEN** the project detail view shows line items
- **THEN** the line items are shown as rows of a tree widget under a header row with the columns CBS code, Description, Qty, Unit price, Total, and selecting a row plus Delete removes that row

### Requirement: Show line items in a hierarchical CBS view
The system SHALL display the project's line items in a hierarchy of the
template's CBS entries: the tree SHALL show every entry whose subtree
contains at least one line item plus all of its ancestor entries. Each
entry row SHALL show the entry's code, its localized title, and the
aggregated Total of all line items in its subtree. Each line item SHALL
appear as a child row of its entry and SHALL show its own text in the
Description column (the Details column no longer exists).

#### Scenario: Aggregated higher levels
- **WHEN** a project has line items assigned to leaf entries below a common parent entry
- **THEN** the parent entry's row shows the sum of those line items' totals in the Total column

#### Scenario: Only costed entries and their parents shown
- **WHEN** the template contains entries without any costs in their subtree
- **THEN** those entries are not shown in the tree

#### Scenario: Entry row columns
- **WHEN** an entry row is shown in the tree
- **THEN** only the CBS code, the Description (entry title), and the aggregated Total columns carry content; Qty and Unit price stay empty

#### Scenario: Line-item row shows its text in the Description column
- **WHEN** a line-item row is shown in the tree
- **THEN** the row's Description column shows the line item's own text and there is no separate Details column

### Requirement: Configure the line-item table columns
The system SHALL let users choose the visible columns and their order in
the items table via the Columns dialog opened from a gear button at the
header's right end, oriented at the project overview's column
configuration. The CBS code column SHALL always be visible and first. The
configuration SHALL be persisted in the preferences and restored on the
next start. The items table SHALL NOT have a Details column.

#### Scenario: Hiding and reordering columns
- **WHEN** the user unchecks a column or moves a row in the Columns dialog and accepts
- **THEN** the items table shows the chosen columns in the chosen order and the configuration is stored

#### Scenario: CBS code stays first
- **WHEN** the stored configuration does not contain the CBS code column or places it elsewhere
- **THEN** the CBS code column is still shown as the first column

#### Scenario: Stored configuration names the removed Details column
- **WHEN** a persisted column configuration still contains the `details` key from before its removal
- **THEN** the key is ignored and the items table shows the remaining configured columns without error
