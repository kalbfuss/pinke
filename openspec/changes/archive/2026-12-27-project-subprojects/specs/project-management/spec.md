# project-management Delta

## ADDED Requirements

### Requirement: Create and list subprojects in the project detail view
A project SHALL have subprojects, each defined by a non-empty name and an
optional description and belonging to exactly one project. The project
detail view SHALL list the project's subprojects in a read-only tree above
the line-items tree (columns "No.", "Name", "Description") and SHALL offer
a toolbar action "Add subproject" opening a create panel (Name, Description,
Save) on the right of the detail view.

#### Scenario: Create a subproject in the detail view
- **WHEN** the user activates "Add subproject" in a project's detail view, enters a name and a description, and activates Save
- **THEN** the subproject is stored with the project, and the subprojects tree shows a new row with the next number, the name, and the description

#### Scenario: Subprojects are numbered sequentially
- **WHEN** a project has several subprojects
- **THEN** the subprojects tree numbers them "01", "02", … in creation order, starting at 1 with two digits

#### Scenario: Empty name is rejected
- **WHEN** the user activates Save in the subproject panel with an empty name
- **THEN** no subproject is created and the panel shows a validation error

#### Scenario: Subprojects are listed when the project opens
- **WHEN** the user opens a project that has subprojects
- **THEN** the detail view lists them numbered in the subprojects tree above the line-items tree
