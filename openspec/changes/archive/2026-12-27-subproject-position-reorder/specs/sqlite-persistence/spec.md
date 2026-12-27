# sqlite-persistence Delta

## MODIFIED Requirements

### Requirement: Persist subprojects
The system SHALL store each subproject in a `subprojects` table (id,
project_id, name, description, position), creating the table on existing
databases and backfilling the position in creation order. Deleting a
project SHALL delete its subprojects; subprojects SHALL be snapshot-versioned
and undoable like the other data tables. New subprojects SHALL be appended
at the end; deleting or reordering SHALL renumber positions densely.

#### Scenario: Old database gains the subprojects table
- **WHEN** an existing database without the `subprojects` table is opened
- **THEN** the table (and its history table) is created and the project's subproject list is empty

#### Scenario: Subprojects roundtrip
- **WHEN** a subproject is created for a project and the projects are listed again
- **THEN** the subproject is returned with its project, name, description, and position in list order

#### Scenario: Deleting a project deletes its subprojects
- **WHEN** a project with subprojects is deleted
- **THEN** its subprojects are deleted with it

#### Scenario: Subproject creation is undoable and versioned
- **WHEN** a subproject is created and then undone
- **THEN** the subproject is removed again, and the `subprojects_version` history table records the insert and the delete

#### Scenario: Reordering and deleting subprojects renumbers positions
- **WHEN** subprojects are reordered or one is deleted
- **THEN** the remaining subprojects have dense consecutive positions in the new order, and the changes are versioned and undoable
