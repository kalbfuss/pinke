# app-shell Delta

## MODIFIED Requirements

### Requirement: Uniform padding inside table cells
Every table and tree of the application SHALL inset every cell's content
and every header section's label by the same horizontal padding on both
sides, so column contents and header labels do not sit flush against the
column edges. The content-based minimum column width SHALL include that
padding on both sides, so padded content is always fully shown. Column
resizing by dragging header boundaries SHALL remain available exactly as
before.

#### Scenario: All tables and trees use the same cell padding
- **WHEN** any columned view of the application is shown (overview tree, line-item tree, CBS tables, allocation table, dialog tables)
- **THEN** every cell's content is inset by the same horizontal padding on both sides in all of them

#### Scenario: Header sections use the same padding
- **WHEN** any columned view of the application shows its header row
- **THEN** every header section's label is inset by the same horizontal padding on both sides as the cells below it

#### Scenario: Minimum column width includes the padding
- **WHEN** a column's width is derived from its content (header label plus cell texts)
- **THEN** the derived minimum includes the cell padding on both sides, so the padded content is fully shown

#### Scenario: Column resizing still works
- **WHEN** the user drags a column boundary of a resizable table (e.g. the project overview)
- **THEN** the column takes the dragged width (never below the padded content minimum) and the width is persisted, exactly as before the padding was introduced
