# Delta for line-item-estimation

## MODIFIED Requirements

### Requirement: Show the CBS code with each line item
The system SHALL display the project's line items in a table widget (QTableWidget) with a header row and the columns CBS code, Description, Qty, Unit price, and Total; rows are selectable (whole-row selection, selected row highlighted), and the Delete action in the toolbar applies to the selected row; each line-item row displays its CBS code in the first column.

#### Scenario: Viewing line items with codes
- **WHEN** the project detail view shows line items that have CBS codes
- **THEN** each line-item row displays its CBS code in the table's CBS code column

#### Scenario: Line-item table with header
- **WHEN** the project detail view shows line items
- **THEN** the line items are shown as rows of a table widget under a header row with the columns CBS code, Description, Qty, Unit price, Total, and selecting a row plus Delete removes that row
