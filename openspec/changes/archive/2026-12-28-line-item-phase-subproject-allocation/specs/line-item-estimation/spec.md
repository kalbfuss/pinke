# line-item-estimation Delta

## ADDED Requirements

### Requirement: Allocate a line item to project phases and subprojects
A line item SHALL be allocatable to combinations of the project's phases and
subprojects. Each allocation row SHALL carry a phase (or none), a subproject
(or none), and a quantity; the (phase, subproject) combination SHALL be unique
per line item. The line item's own quantity SHALL be the sum of its
allocation quantities, so line and project totals are unchanged.

#### Scenario: Store allocations on save
- **WHEN** the user edits the allocation table of a line item and activates Save
- **THEN** the allocation rows are stored with the line item and the item's quantity is the sum of the row quantities

#### Scenario: Duplicate combination is rejected
- **WHEN** the user enters the same phase/subproject combination in two rows and activates Save
- **THEN** nothing is stored and the panel shows a validation error

### Requirement: Edit the allocations in a table in the line-item detail panel
The line-item detail panel SHALL contain an editable table with the columns
"Project phase", "Subproject", "Quantity", "Total in local currency", and
"Total" instead of a plain quantity field and separate total displays. The
"Project phase" and "Subproject" cells SHALL be combo boxes limited to the
project's configured phases/subprojects (plus an empty entry). The
"Quantity" cell SHALL accept a user-entered number. The row count SHALL be
variable and a new empty row SHALL be appended automatically when the last
row is filled. The "Total in local currency" (quantity x unit price in the
item's currency) and "Total" (converted into the project's primary currency)
columns SHALL be computed, not editable, and SHALL be visually distinguished
by color. Below the table the grand totals in local currency and in the
project's currency SHALL be shown, and the table's height SHALL follow the
row count automatically.

#### Scenario: Phase and subproject cells are limited to the project's entries
- **WHEN** the user opens a combo cell of the allocation table
- **THEN** the list offers only the project's configured phases (or subprojects) plus an empty entry

#### Scenario: Rows are added automatically
- **WHEN** the user fills the last row of the allocation table
- **THEN** a new empty row is appended automatically

#### Scenario: Computed total cells are read-only and colored
- **WHEN** the user edits a quantity in the allocation table
- **THEN** the row's "Total in local currency" and "Total" cells update automatically, cannot be edited, and are shown with a distinct background color

#### Scenario: Grand totals below the table
- **WHEN** the allocation table has rows with quantities
- **THEN** the grand total in local currency and the grand total in the project's currency are shown below the table and the table height fits the row count

### Requirement: Show project-currency costs grouped by phase and subproject in the line-item tree
The line-item tree SHALL show, after its static columns, the costs in the
project's currency in columns grouped by "Project phase" and "Subprojects":
one column per configured phase and one per configured subproject, each group
closed by a "Grand total" column. Line-item rows SHALL show their converted
allocation total in the column of their phase/subproject; entry rows SHALL
aggregate each column over their child rows.

#### Scenario: Grouped columns with grand totals
- **WHEN** the project has phases and subprojects and the line-item tree is shown
- **THEN** the tree has one column per phase and one per subproject (project-currency amounts), each group followed by a "Grand total" column, with entry rows aggregating and item rows showing their allocated totals
