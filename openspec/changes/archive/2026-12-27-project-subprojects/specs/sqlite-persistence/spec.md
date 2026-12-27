# sqlite-persistence Delta

## ADDED Requirements

### Requirement: Persist subprojects
The system SHALL store each subproject in a `subprojects` table (id,
project_id referencing the owning project, name, description; empty string
default), creating the table on existing databases automatically. Deleting
a project SHALL delete its subprojects. Subprojects SHALL be included in
undo/redo snapshots and SHALL be versioned like the other data tables
(`subprojects_version` history table, created automatically on startup).

#### Scenario: Old database gains the subprojects table
- **WHEN** an existing database without the `subprojects` table is opened
- **THEN** the table (and its history table) is created and the project's subproject list is empty

#### Scenario: Subprojects roundtrip
- **WHEN** a subproject is created for a project and the projects are listed again
- **THEN** the subproject is returned with its project, name, and description in creation order

#### Scenario: Deleting a project deletes its subprojects
- **WHEN** a project with subprojects is deleted
- **THEN** its subprojects are deleted with it

#### Scenario: Subproject creation is undoable and versioned
- **WHEN** a subproject is created and then undone
- **THEN** the subproject is removed again, and the `subprojects_version` history table records the insert and the delete
