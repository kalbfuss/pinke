# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Allocate a line item to project phases and subprojects
A line item SHALL be allocatable to combinations of the project's phases and
subprojects. Each saved allocation row SHALL carry both a phase and a
subproject (rows where the phase or the subproject is not set SHALL be deleted
when Save is activated, not stored); the row SHALL carry a quantity and the
(phase, subproject) combination SHALL be unique per line item. The line
item's own quantity SHALL be the sum of its allocation quantities, so line and
project totals are unchanged.

#### Scenario: Store allocations on save
- **WHEN** the user edits the allocation table of a line item and activates Save
- **THEN** the allocation rows with both a phase and a subproject are stored with the line item and the item's quantity is the sum of the row quantities

#### Scenario: Duplicate combination is rejected
- **WHEN** the user enters the same phase/subproject combination in two rows and activates Save
- **THEN** nothing is stored and the panel shows a validation error

#### Scenario: Incomplete rows are deleted on save
- **WHEN** the user activates Save with allocation rows where the phase or the subproject is not set
- **THEN** those rows are not stored and disappear from the reloaded panel; only complete rows count toward the item's quantity
