# project-management Delta

## MODIFIED Requirements

### Requirement: Create and list subprojects in the project detail view
A project SHALL have subprojects, each defined by a non-empty name and an
optional description and belonging to exactly one project. The detail view
of the project overview (the project panel right of the overview tree)
SHALL list the selected project's subprojects in a read-only tree (columns
"No.", "Name", "Description") and SHALL offer a toolbar action
"Add subproject". The cost tab of a project SHALL NOT configure
subprojects.

#### Scenario: Create a subproject in the detail view
- **WHEN** the user selects a project in the overview, activates "Add subproject", enters a name and a description, and activates Save
- **THEN** the subproject is stored with the project, and the project panel's subprojects tree shows a new row with the next number, the name, and the description

#### Scenario: Subprojects are numbered sequentially
- **WHEN** a project has several subprojects
- **THEN** the subprojects tree numbers them "01", "02", … in creation order, starting at 1 with two digits

#### Scenario: Empty name is rejected
- **WHEN** the user activates Save in the subproject panel with an empty name
- **THEN** no subproject is created and the panel shows a validation error

#### Scenario: Subprojects are listed when the project opens
- **WHEN** the user selects a project that has subprojects in the overview
- **THEN** the project panel lists them numbered in the subprojects tree
