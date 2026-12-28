# project-management Delta

## MODIFIED Requirements

### Requirement: Create and list subprojects in the project detail view
A project SHALL have subprojects (non-empty name, optional description, one
owning project, persisted position). The overview's detail view SHALL list
the selected project's subprojects in a read-only tree with columns "Pos."
(two-digit position, width fitted to content) and "Name" (remaining width),
plus Add/Edit/Delete buttons above the panel's Save/Delete. Add SHALL open a
dialog of at least 480x320; Edit SHALL open it prefilled for the selected row
(double-click is equivalent); the list SHALL support drag'n'drop reordering;
Save SHALL store pending subproject changes first. The subprojects section
SHALL sit flush directly under the "Short description" field, with no spacing
between the field, the section label, the tree, and its buttons.

#### Scenario: Create a subproject in the detail view
- **WHEN** the user selects a project in the overview, activates the Add button of the subprojects section, enters a name and a description in the dialog, and accepts
- **THEN** the subproject is stored with the project at the end of the list, and the subprojects tree shows a new row with the next number and the name

#### Scenario: Subprojects are numbered sequentially
- **WHEN** a project has several subprojects
- **THEN** the subprojects tree numbers them "01", "02", … in list order, starting at 1 with two digits in the "Pos." column, whose width fits the two-digit numbers while "Name" takes the remaining width

#### Scenario: Empty name is rejected
- **WHEN** the user accepts the subproject dialog with an empty name
- **THEN** no subproject is created and the dialog shows a validation error

#### Scenario: Subprojects are listed when the project opens
- **WHEN** the user selects a project that has subprojects in the overview
- **THEN** the project panel lists them numbered in the subprojects tree

#### Scenario: The subprojects section sits flush under the short description
- **WHEN** the project detail view is shown
- **THEN** the "Subprojects" label, the subprojects tree, and the Add/Edit/Delete row directly follow the "Short description" field with no spacing between them (gaps elsewhere in the panel remain)

#### Scenario: Edit a subproject via the Edit button or a double-click
- **WHEN** the user selects a subproject row and activates the Edit button (or double-clicks the row), changes the name or description in the prefilled dialog, and accepts
- **THEN** the subproject's name and description are updated (id and position unchanged, undoable), and the list shows the new name in place

#### Scenario: Reorder by drag'n'drop and save
- **WHEN** the user reorders the subprojects by drag'n'drop in the list and then presses the panel's Save
- **THEN** the position numbers in the list already follow the dragged order immediately after the drag ("01", "02", … in the new sequence), the new order is stored (positions updated) only now — before the project data is saved — and the list keeps the new order

#### Scenario: Dropping a row onto another row moves it without losing a row
- **WHEN** the user drags a subproject row onto another row, between two rows, or onto the empty area of the list
- **THEN** the drop is routed through the model with the invisible root as parent, so the dragged row is inserted at the indicated top-level position and the view then removes the source row: exactly the dragged row changes place — no row disappears, becomes a hidden child, or is duplicated, and all rows stay top-level

#### Scenario: Delete a subproject
- **WHEN** the user selects a subproject row and activates the Delete button of the subprojects section and confirms
- **THEN** the subproject is deleted and the remaining subprojects are renumbered densely
