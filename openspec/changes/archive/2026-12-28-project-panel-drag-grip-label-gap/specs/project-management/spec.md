# project-management Delta

## MODIFIED Requirements

### Requirement: Persist the description field height
The system SHALL edit the short description in a multi-line text field whose
height the user can adjust by dragging the field's bottom edge, and SHALL
persist an adjusted height so the field reopens at that height after a
restart. In the project detail view the field has no internal buffer pane: the
field itself takes the dragged height, so enlarging it pushes the content
below it (the subprojects and phases sections) down. The field's bottom edge
SHALL carry a visible drag grip — a thin strip with a painted grip line and a
vertical-resize cursor — so the height can be adjusted with the mouse.

#### Scenario: Adjusting the height
- **WHEN** the user drags the description field's bottom edge to a new height, quits, and relaunches the application
- **THEN** the description field reopens at the adjusted height

#### Scenario: Enlarging the field pushes the content down
- **WHEN** the user drags the description field's bottom edge downward in the project detail view
- **THEN** the field grows and the subprojects and phases sections below it move down accordingly

#### Scenario: The bottom edge is a visible drag grip
- **WHEN** the project detail view is shown
- **THEN** the description field's bottom edge shows a thin grip strip (grip line, vertical-resize cursor on hover) that can be dragged with the mouse to change the field height

### Requirement: Create and list subprojects in the project detail view
A project SHALL have subprojects (non-empty name, optional description, one
owning project, persisted position). The overview's detail view SHALL list
the selected project's subprojects in a read-only tree with columns "Pos."
(two-digit position, width fitted to content) and "Name" (remaining width),
plus Add/Edit/Delete buttons above the panel's Save/Delete. Add SHALL open a
dialog of at least 480x320; Edit SHALL open it prefilled for the selected row
(double-click is equivalent); the list SHALL support drag'n'drop reordering;
Save SHALL store pending subproject changes first. The subprojects section
SHALL sit flush directly under the "Short description" field, with no buffer or
spacing between the field and the section label; between the section label and
the tree SHALL be the same gap as between the "Short description" label and
its text field.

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
- **THEN** the "Subprojects" label directly follows the "Short description" field with no buffer or spacing between them, and the same gap separates the label from the subprojects tree as separates the "Short description" label from its text field (gaps elsewhere in the panel remain)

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

### Requirement: Define project phases per project
A project SHALL have phases, each defined by an id, a position, a name
(non-empty), and an optional description. The overview's detail view SHALL
list the selected project's phases in a read-only tree with columns "Pos."
(two-digit position, width fitted to content) and "Name" (remaining width),
plus Add/Edit/Delete buttons, oriented on the subprojects section: Add SHALL
open a dialog of at least 480x320, Edit SHALL open it prefilled for the
selected row (double-click is equivalent), and the list SHALL support
drag'n'drop reordering stored first on Save. Phases SHALL be undoable. The
phases section SHALL follow the subprojects section with the panel's normal
spacing between the two sections; between the phases label and its tree SHALL
be the same gap as between the "Short description" label and its text field.

#### Scenario: Create a phase in the detail view
- **WHEN** the user selects a project, activates the Add button of the phases section, enters a name and a description in the dialog, and accepts
- **THEN** the phase is stored with the project at the end of the list, and the phases tree shows a new row "01" with the name

#### Scenario: Phases are numbered sequentially and reorderable by drag'n'drop
- **WHEN** the user reorders the phases by drag'n'drop in the list and then presses the panel's Save
- **THEN** the "Pos." numbers follow the dragged order immediately, and the new order is stored (positions updated) before the project data is saved

#### Scenario: Edit a phase via the Edit button or a double-click
- **WHEN** the user selects a phase row and activates the Edit button (or double-clicks the row), changes the name or description in the prefilled dialog, and accepts
- **THEN** the phase's name and description are updated (id and position unchanged, undoable), and the list shows the new name in place

#### Scenario: Delete a phase
- **WHEN** the user selects a phase row and activates the Delete button of the phases section and confirms
- **THEN** the phase is deleted and the remaining phases are renumbered densely

#### Scenario: Empty phase name is rejected
- **WHEN** the user accepts the phase dialog with an empty name
- **THEN** no phase is created/updated and the dialog shows a validation error

#### Scenario: Normal spacing between the subprojects and phases sections
- **WHEN** the project detail view is shown
- **THEN** a normal gap separates the subprojects section's Add/Edit/Delete row from the "Project phases" label, and the same gap as between the "Short description" label and its text field separates the "Project phases" label from the phases tree
