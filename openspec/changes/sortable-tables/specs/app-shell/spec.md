# Spec Delta

## ADDED Requirements

### Requirement: Sort tables by clicking a column header
The system SHALL sort the project overview, line-item, and CBS template tables by the clicked column's content: the first click on a column header sorts ascending, clicking the same header again sorts descending, and the active sort column and direction SHALL be shown by an arrow in the header. Numeric columns SHALL compare by numeric value and text columns lexicographically. The CBS entry table SHALL NOT be sortable and SHALL remain in tree order.

#### Scenario: First click sorts ascending
- **WHEN** the user clicks the "Total" column header of the project overview
- **THEN** the rows are sorted by total ascending and the header shows an ascending sort arrow

#### Scenario: Second click sorts descending
- **WHEN** the user clicks the same column header again
- **THEN** the rows are sorted by that column descending and the header shows a descending sort arrow

#### Scenario: Clicking another column switches the sort
- **WHEN** the user clicks a different column header
- **THEN** the table is sorted by that column ascending

#### Scenario: Numeric columns compare by value
- **WHEN** the user sorts the line-item table by Qty and the items have quantities 2 and 10
- **THEN** the item with quantity 2 appears before the item with quantity 10

#### Scenario: Sort survives a data refresh
- **WHEN** the user has sorted a table and the table's data changes (e.g. a line item is added)
- **THEN** the table remains sorted by the active column and direction

#### Scenario: CBS entry table is not sortable
- **WHEN** the user clicks a column header of the CBS entry table
- **THEN** the entry order does not change and the tree order is preserved
