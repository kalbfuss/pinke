# project-management Delta

## MODIFIED Requirements

### Requirement: Reorder the overview columns
The system SHALL let users reorder the overview columns by dragging header
sections and in the Columns dialog, with the Name column always remaining
the first column. The column order SHALL be persisted in the preferences
and restored on the next start. Column widths SHALL be persisted by column
identity, not by position, so a width stays with its column across
reordering and restarts.

#### Scenario: Dragging a column to a new position
- **WHEN** the user drags a header section to another position
- **THEN** the column moves there with its width and its data, and the new order is stored in the preferences

#### Scenario: Reordering in the Columns dialog
- **WHEN** the user selects a column row in the Columns dialog and activates Up or Down
- **THEN** the row moves accordingly, and accepting the dialog applies and stores the new order

#### Scenario: Name stays first
- **WHEN** the user drags the Name column away from the first position, drags another column to the front, or tries to move the Name row or move a row above it in the dialog
- **THEN** the Name column remains (or returns to) the first position

#### Scenario: Order survives a restart
- **WHEN** the user restarts the application after reordering columns
- **THEN** the overview shows the columns in the persisted order

#### Scenario: Width follows the column identity
- **WHEN** the user resized a column, reorders the columns, and restarts the application
- **THEN** each column keeps its own width at its new position

#### Scenario: Sorting after reordering
- **WHEN** the user sorts by a column that was moved to a different position
- **THEN** the rows sort by that column's values and the sort indicator shows on the moved column
