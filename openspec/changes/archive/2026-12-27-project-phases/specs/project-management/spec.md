# project-management Delta

## ADDED Requirements

### Requirement: Define project phases per project
A project SHALL have phases, each defined by an id, a position, a name
(non-empty), and an optional description. The overview's detail view SHALL
list the selected project's phases in a read-only tree with columns "Pos."
(two-digit position, width fitted to content) and "Name" (remaining width),
plus Add/Edit/Delete buttons, oriented on the subprojects section: Add SHALL
open a dialog of at least 480x320, Edit SHALL open it prefilled for the
selected row (double-click is equivalent), and the list SHALL support
drag'n'drop reordering stored first on Save. Phases SHALL be undoable.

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
