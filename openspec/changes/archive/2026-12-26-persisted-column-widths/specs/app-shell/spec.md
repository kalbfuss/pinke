# Spec Delta

## MODIFIED Requirements

### Requirement: Tables use the full available width
The system SHALL stretch the columns of every table so the table uses the
full width available in its view, and SHALL let the user adjust individual
column widths by dragging the column boundaries in the header. Adjusted
widths SHALL be persisted per table and restored on the next start; the
last column absorbs any remaining space.

#### Scenario: Resizing the window
- **WHEN** the user widens or narrows the main window
- **THEN** the table still fills the available width

#### Scenario: First run without saved widths
- **WHEN** no column widths have been saved for a table
- **THEN** its columns stretch to fill the available width as before

#### Scenario: Dragging a column boundary
- **WHEN** the user drags a column boundary in the table header
- **THEN** the column left of the boundary takes the dragged width

#### Scenario: Adjusted widths persist across restarts
- **WHEN** the user adjusts column widths, quits, and relaunches the application
- **THEN** the table shows the adjusted widths again
