# app-shell Delta

## MODIFIED Requirements

### Requirement: Tables use the full available width
The system SHALL let the user adjust column widths by dragging header
boundaries and SHALL persist them per table across restarts. Every column
SHALL have a content-derived minimum width that layout never undershoots;
when space runs out, columns overflow past the window edge (horizontal
scrollbar) instead. The last column absorbs remaining space so tables fill
the view width — the line-item table is exempt and always content-fits its
columns (see line-item-estimation).

#### Scenario: Resizing the window
- **WHEN** the user widens or narrows the main window
- **THEN** the table still fills the available width

#### Scenario: First run without saved widths
- **WHEN** no column widths have been saved for a table
- **THEN** its columns stretch to fill the available width, each at least at its content minimum

#### Scenario: Dragging a column boundary
- **WHEN** the user drags a column boundary in the table header
- **THEN** the column left of the boundary takes the dragged width, never below its content minimum

#### Scenario: Widening past the minimum
- **WHEN** the user widens a column so far that the last column would shrink below its content minimum
- **THEN** the columns overflow past the window edge and a horizontal scrollbar appears instead of undershooting the minimum

#### Scenario: Narrowing past the minimum
- **WHEN** the user drags a boundary left beyond the column's content minimum
- **THEN** the column stops at its content minimum

#### Scenario: Adjusted widths persist across restarts
- **WHEN** the user adjusts column widths, quits, and relaunches the application
- **THEN** the table shows the adjusted widths again
