# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Line-item table columns fit their content exactly
The line-item table (items tree) SHALL size every column — including the
last one and the dynamic phase/subproject/"Grand total" columns — to its
content (header label plus cell texts, with tree indentation) plus a fixed
spacing allowance; the table SHALL NOT stretch the last column to fill the
available width, leaving unused space empty at the right. Column widths
SHALL follow the content automatically when rows or texts change, and user
drags SHALL snap back to the content width.

#### Scenario: Last column does not stretch
- **WHEN** the line-item table is shown in a wide window
- **THEN** the columns are content-fitted and the table does not fill the whole width; no column is wider than its content plus the spacing allowance needs

#### Scenario: Columns grow with the content
- **WHEN** a line item with a long description is added to the project
- **THEN** the Description column grows to fully show the text

#### Scenario: User drag snaps back to the content width
- **WHEN** the user drags a column boundary of the line-item table
- **THEN** the column returns to its content width and no width is persisted for the line-item table
