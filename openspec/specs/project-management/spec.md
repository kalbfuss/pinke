# project-management Specification

## Purpose

Lets users manage cost-estimation projects: creating, listing, opening, and deleting the projects whose costs the application estimates.

## Requirements

### Requirement: Create a project with a non-empty name
The system SHALL allow creating a new project with a non-empty name and a
CBS template (defaulting to the built-in SIA BKP template) via the editable
detail panel right of the project overview tree, opened from the toolbar or
the File menu, and SHALL reject an empty name. The new project SHALL be
created inside the selected folder (at the top level when no folder is
selected).

#### Scenario: Creating a project successfully
- **WHEN** the user opens the detail panel for a new project, enters a non-empty name, and activates Save
- **THEN** the project is created with the built-in SIA BKP template, stored, and appears in the project list inside the selected folder

#### Scenario: Creating a project with another CBS template
- **WHEN** the user enters a non-empty name, picks a different template in the detail panel, and activates Save
- **THEN** the project is created with that template, stored, and appears in the project list

#### Scenario: Rejecting an empty name
- **WHEN** the user activates Save in the detail panel with an empty name
- **THEN** no project is created and an error message is shown in the panel

### Requirement: Change the project's CBS template only while it has no line items
The system SHALL allow switching a project's CBS template in the detail
panel only while the project has no line items. Once the project contains at
least one line item (whose CBS code belongs to the current template), saving
a different template SHALL be rejected with an error message in the panel,
and the project SHALL keep its current template. Saving with the unchanged
template SHALL stay allowed even when the project has line items.

#### Scenario: Switching the template of an empty project
- **WHEN** the user picks a different CBS template for a project without line items and activates Save
- **THEN** the project's template is changed and stored

#### Scenario: Switching the template of a project with line items is rejected
- **WHEN** the project has at least one line item, the user picks a different CBS template and activates Save
- **THEN** nothing is changed, the project keeps its template, and an error message is shown in the panel

#### Scenario: Saving with the unchanged template works with line items present
- **WHEN** the project has line items and the user activates Save without changing the template
- **THEN** the save succeeds and the template is unchanged

### Requirement: List all projects
The system SHALL show every stored project in the project overview as a
tree widget (QTreeWidget) with a header row, listing each project by name
inside its folder hierarchy (top-level projects at the root), with
whole-row selection. The tree SHALL offer the columns Name, CBS, Sponsor,
Project manager, Location, and Total; the visible columns are fixed to
Name, Sponsor, Project manager, and Total (see the fixed-columns
requirement), CBS and Location are always hidden.

#### Scenario: Viewing the project list
- **WHEN** the project overview tab is displayed
- **THEN** every stored project is listed by name in the tree under the headers Name, Sponsor, Project manager, and Total, nested inside its folder

#### Scenario: Selecting a project row
- **WHEN** the user clicks a project's row in the overview tree
- **THEN** the whole row is selected (highlighted) and the toolbar actions apply to it

### Requirement: Open a project
The system SHALL open the detail view of a project in its own tab when the
user double-clicks the project's row in the project overview tree.

#### Scenario: Selecting a project
- **WHEN** the user double-clicks a project row in the overview tree
- **THEN** the project's detail tab is opened (or focused if already open) and shows the project name, its CBS template, and its line items

### Requirement: Delete a project with its line items
The system SHALL delete a project only after user confirmation, removing its
line items as well; the Delete toolbar action applies to the selected row of
the project overview tree (folders are deleted per the project-folders
specification).

#### Scenario: Confirming deletion
- **WHEN** the user selects a project row, activates Delete, and confirms the deletion
- **THEN** the project and all of its line items are permanently removed and no longer listed

#### Scenario: Cancelling deletion
- **WHEN** the user cancels the deletion confirmation
- **THEN** the project and its line items remain unchanged

### Requirement: Show the total cost per project in the overview
The system SHALL display each project's total cost in a "Total" column of
the project overview tree, formatted as a currency amount with two decimal
places, and SHALL show updated totals whenever the overview tab is
displayed.

#### Scenario: Project with line items
- **WHEN** the project overview is displayed and a project has line items of 2 x 50.00 and 3 x 10.50
- **THEN** the project's row shows 131.50 in the Total column

#### Scenario: Project without line items
- **WHEN** the project overview is displayed and a project has no line items
- **THEN** the project's row shows 0.00 in the Total column

#### Scenario: Totals update after edits
- **WHEN** the user changes line items in a project tab and switches back to the project overview tab
- **THEN** the Total column shows the updated totals

### Requirement: Show and edit project details beside the table
The system SHALL show an editable detail panel right of the project overview
tree when the user clicks a project row, displaying all project data (name,
CBS template, sponsor, project manager, location, short description). The
panel SHALL offer Save and Delete buttons and a close symbol in its
top-right corner, SHALL be closable again, and SHALL replace any modal
project edit dialog. The additional data SHALL NOT appear as tree columns.

#### Scenario: Clicking a project row
- **WHEN** the user clicks a project's row in the overview tree
- **THEN** the detail panel right of the tree shows all of that project's data in editable fields

#### Scenario: Saving edited details
- **WHEN** the user changes fields in the detail panel and activates Save
- **THEN** the changed data is stored and shown again when the project is clicked later

#### Scenario: Closing via the corner symbol
- **WHEN** the user activates the close symbol in the panel's top-right corner
- **THEN** the panel is hidden and the project list remains usable

#### Scenario: Deleting from the detail panel
- **WHEN** the user activates Delete in the detail panel and confirms
- **THEN** the project is deleted like via the toolbar Delete action and the panel is hidden

### Requirement: Show Created and Last modified in the project detail panel
The system SHALL show the read-only fields "Created" and "Last modified" in
the project detail panel right of the overview tree, formatted as date and
time of the active interface language's locale. In create mode (before the
project exists) both fields SHALL show a placeholder dash. The fields SHALL
NOT be editable.

#### Scenario: Timestamps of an existing project
- **WHEN** the user clicks a project row in the overview tree
- **THEN** the detail panel shows the project's "Created" and "Last modified" timestamps, locale-formatted

#### Scenario: Create mode shows a placeholder
- **WHEN** the detail panel is opened in create mode (Add project)
- **THEN** both timestamp fields show a dash and are not editable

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

### Requirement: The project detail panel blends with the window background
The editable detail panel right of the project overview tree SHALL NOT paint
its own darker background; it SHALL show the same background as the rest of
the window (the scroll area's viewport SHALL NOT auto-fill a separate color).

#### Scenario: Panel background matches the window
- **WHEN** the project detail panel is open right of the overview tree
- **THEN** the panel's background is the same lighter gray as the rest of the window, not a darker gray

### Requirement: Adjust and persist the panel width
The system SHALL let the user adjust the detail panel's width by dragging
its left edge, with the tree taking the remaining width, and SHALL persist
an adjusted width so the panel reopens at that width after a restart. The
panel SHALL NOT shrink below its minimum width.

#### Scenario: Dragging the left edge
- **WHEN** the user drags the panel's left edge
- **THEN** the panel width changes and the tree takes the remaining width

#### Scenario: Adjusted width survives a restart
- **WHEN** the user adjusts the panel width, quits, and relaunches the application
- **THEN** the panel reopens at the adjusted width

#### Scenario: Minimum width is kept
- **WHEN** the user drags the left edge far to the left
- **THEN** the panel stops at its minimum width instead of collapsing

### Requirement: Distinguish entry kinds by icons in the overview tree
The system SHALL show a kind icon in front of the name in the Name column of
every row of the project overview tree: a folder icon for folder rows and a
document icon for project rows, so users can tell the two entry kinds apart
at a glance. The icons SHALL be the platform's native standard icons.

#### Scenario: Viewing folder rows
- **WHEN** the project overview tree is displayed with at least one folder
- **THEN** every folder row shows a folder icon in front of its name

#### Scenario: Viewing project rows
- **WHEN** the project overview tree is displayed with at least one project
- **THEN** every project row shows a document icon in front of its name,
  visually distinct from the folder icon

### Requirement: Fixed columns of the project overview
The project overview SHALL show exactly the columns Name, Sponsor, Project
manager, and Total; the CBS and Location columns SHALL always be hidden.
There SHALL be no button, menu, or dialog to configure the visible columns
of the overview (no gear symbol in its header), and its column order SHALL
NOT be changeable (the header sections are not movable). A persisted column
configuration for the overview SHALL be ignored: the fixed columns are shown
regardless of stored settings. The columns SHALL be content-fitted (content
plus the spacing allowance to the neighboring columns), the user SHALL be
able to adjust every column's width by dragging its header boundary, and the
widths SHALL be persisted per column and restored on the next start.

#### Scenario: Fixed visible columns
- **WHEN** the project overview is shown
- **THEN** the columns Name, Sponsor, Project manager, and Total are visible and the CBS and Location columns are hidden

#### Scenario: No columns configuration UI
- **WHEN** the overview header is shown
- **THEN** it has no gear button, and no popup menu or dialog for column visibility can be opened from it

#### Scenario: Stored configuration is ignored
- **WHEN** a persisted column configuration exists for the overview
- **THEN** it is ignored without error and the overview shows the fixed columns

#### Scenario: Widths are content-fitted, adjustable, and persisted
- **WHEN** the user drags a column boundary of the overview
- **THEN** the column takes the dragged width (never below its content plus the spacing allowance) and the width is stored per column and restored on the next start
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

### Requirement: Scroll the project detail view vertically when space is tight
The project detail view SHALL place all its elements (form, short
description, subprojects and phases sections, error label, Save/Delete) in a
vertically scrollable area: when the view's height is not sufficient to
place all elements, a vertical scrollbar SHALL appear and every element
SHALL stay reachable by scrolling. The horizontal scrollbar SHALL stay off.

#### Scenario: Vertical scrollbar appears when the window is short
- **WHEN** the project detail view is shown in a window too short to place all elements
- **THEN** the panel shows a vertical scrollbar and all elements are reachable by scrolling

#### Scenario: No horizontal scrollbar
- **WHEN** the project detail view is shown at any width
- **THEN** no horizontal scrollbar appears

### Requirement: Structure of the rebuilt project detail view
The project detail view (the panel right of the overview tree) SHALL be laid
out top to bottom as: an X close button in the top-right corner; a form with
the fields Name, Folder, CBS template, Currency, Sponsor, Project manager,
and Location in this order; the "Short description" text editor whose height
the user adjusts with the mouse at its bottom edge (visible grip, persisted);
under it with the panel's normal gap the "Subprojects" section (label,
normal gap, a table with the columns "Pos." and "Name", then the
Add/Edit/Delete buttons); a normal gap; the "Project phases" section with
the same structure; and last
the Save and Delete buttons. Both tables SHALL show the position as two
digits ("01", "02", …), the "Pos." column SHALL be exactly as wide as its
content requires, and the "Name" column SHALL take the remaining width. The
panel SHALL appear right of the projects table, its width SHALL be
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

### Requirement: Assign an immutable UUIDv4 to each project
The system SHALL assign every project a canonical UUID version 4 string when the project is created. After initial assignment, application operations SHALL NOT change the project's UUID. Existing projects without a UUID SHALL receive one during startup migration.

#### Scenario: Creating a project
- **WHEN** a user or storage operation creates a project
- **THEN** the project has a valid UUIDv4 distinct from every other project UUID

#### Scenario: Renaming and reopening a project
- **WHEN** the project is renamed or the application restarts
- **THEN** the project keeps exactly the same UUID

#### Scenario: Copying a project
- **WHEN** a user intentionally duplicates a project directly or within a folder
- **THEN** each copy receives a fresh UUIDv4 different from the source and all other copies

#### Scenario: Migrating an existing project
- **WHEN** startup opens a database whose project row has no UUID
- **THEN** the row receives a UUIDv4 once and keeps it on subsequent startups
