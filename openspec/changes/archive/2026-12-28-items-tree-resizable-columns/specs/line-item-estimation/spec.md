# line-item-estimation Delta

## REMOVED Requirements

### Requirement: Line-item table columns fit their content exactly

## ADDED Requirements

### Requirement: Line-item table columns are content-fitted and user-resizable
The line-item table (items tree) SHALL size every column to its content
plus the fixed spacing allowance and SHALL NOT stretch the last column to
fill the available width. Column widths SHALL follow the content
automatically. The user SHALL be able to adjust any column's width by
dragging its header boundary; the dragged width SHALL apply immediately,
never below the content minimum, and persist where a stable key exists.

#### Scenario: Last column does not stretch
- **WHEN** the line-item table is shown in a wide window
- **THEN** the columns are content-fitted and the table does not fill the whole width, unless the user has widened columns manually

#### Scenario: Columns grow with the content
- **WHEN** a line item with a long description is added to the project
- **THEN** the Description column grows to fully show the text and is never narrower than its content

#### Scenario: User drag resizes and persists
- **WHEN** the user drags a column boundary of the line-item table
- **THEN** the column takes the dragged width (clamped at the content minimum, never narrower than its content) and registry-column widths are persisted and restored on restart
