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
SHALL sit under the "Short description" field with the panel's normal gap
between the field's bottom edge (its drag grip) and the section label;
between the section label and the tree SHALL be the same gap as between the
"Short description" label and its text field.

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
- **THEN** the panel's normal gap separates the bottom edge of the "Short description" field (its drag grip) from the "Subprojects" label, and the same gap separates the label from the subprojects tree as separates the "Short description" label from its text field (gaps elsewhere in the panel remain)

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

### Requirement: Structure of the rebuilt project detail view
The project detail view (the panel right of the overview tree) SHALL be laid
out top to bottom as: an X close button in the top-right corner; a form with
the fields Name, Folder, CBS template, Currency, Sponsor, Project manager,
and Location in this order; the "Short description" text editor whose height
the user adjusts with the mouse at its bottom edge (visible grip, persisted);
under it with the panel's normal gap the "Subprojects" section (label, normal
gap, a table with the columns "Pos." and "Name", then the Add/Edit/Delete
buttons); a normal gap; the "Project phases" section with the same structure;
and last the Save and Delete buttons. Both tables SHALL show the position as
two digits ("01", "02", …), the "Pos." column SHALL be exactly as wide as
its content requires, and the "Name" column SHALL take the remaining width.
The panel SHALL appear right of the projects table, its width SHALL be
adjustable and persisted, and when the window height is not sufficient for
all content a vertical scrollbar SHALL appear (horizontal scrollbar off).
Changes in the panel — including subproject and phase reordering — SHALL be
stored only when the user activates Save.

#### Scenario: Element order of the rebuilt detail view
- **WHEN** the project detail view is shown
- **THEN** the elements appear in the order: close button top-right, Name, Folder, CBS template, Currency, Sponsor, Project manager, Location, Short description editor, Subprojects label/table/Add-Edit-Delete, Project phases label/table/Add-Edit-Delete, Save, Delete

#### Scenario: Tables fit their columns
- **WHEN** the project detail view lists subprojects or phases
- **THEN** the "Pos." column is exactly as wide as its two-digit content and the "Name" column takes the remaining width of the table

#### Scenario: Vertical scrollbar only when needed
- **WHEN** the window is too short for all panel content
- **THEN** the detail view shows a vertical scrollbar and every element stays reachable; at sufficient height no scrollbar appears and no horizontal scrollbar ever appears

#### Scenario: Adjusted editor height persists
- **WHEN** the user drags the bottom edge of the "Short description" editor to a new height and restarts the application
- **THEN** the editor reopens at the adjusted height
