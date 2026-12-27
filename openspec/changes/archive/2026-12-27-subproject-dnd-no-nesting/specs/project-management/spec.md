# project-management Delta

## MODIFIED Requirements

### Requirement: Create and list subprojects in the project detail view
A project SHALL have subprojects (non-empty name, optional description, one
owning project, persisted position). The overview's detail view SHALL list
the selected project's subprojects in a read-only tree showing only the
position (two digits) and the name, with Add/Delete buttons above the
panel's Save/Delete buttons. Add SHALL open a dialog; the list SHALL support
drag'n'drop reordering; Save SHALL store pending subproject changes first.

#### Scenario: Create a subproject in the detail view
- **WHEN** the user selects a project in the overview, activates the Add button of the subprojects section, enters a name and a description in the dialog, and accepts
- **THEN** the subproject is stored with the project at the end of the list, and the subprojects tree shows a new row with the next number and the name

#### Scenario: Subprojects are numbered sequentially
- **WHEN** a project has several subprojects
- **THEN** the subprojects tree numbers them "01", "02", … in list order, starting at 1 with two digits

#### Scenario: Empty name is rejected
- **WHEN** the user accepts the subproject dialog with an empty name
- **THEN** no subproject is created and the dialog shows a validation error

#### Scenario: Subprojects are listed when the project opens
- **WHEN** the user selects a project that has subprojects in the overview
- **THEN** the project panel lists them numbered in the subprojects tree

#### Scenario: Reorder by drag'n'drop and save
- **WHEN** the user reorders the subprojects by drag'n'drop in the list and then presses the panel's Save
- **THEN** the new order is stored (positions updated) before the project data is saved, and the list keeps the new order

#### Scenario: Dropping a row onto another row moves it without losing a row
- **WHEN** the user drags a subproject row onto another row in the list
- **THEN** the dragged row takes the target row's place (or the indicated between-position), no row disappears or becomes a hidden child, and all rows stay top-level

#### Scenario: Delete a subproject
- **WHEN** the user selects a subproject row and activates the Delete button of the subprojects section and confirms
- **THEN** the subproject is deleted and the remaining subprojects are renumbered densely
