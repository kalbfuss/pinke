# Spec Delta

## ADDED Requirements

### Requirement: Create history tables automatically on startup
The system SHALL create the versioning history tables (one `transaction`
table and one `*_version` history table per versioned entity) automatically
when a database is opened, both for new databases and for databases created
before versioning was introduced, without altering or losing existing data.

#### Scenario: New database gets history tables
- **WHEN** the application creates a new database
- **THEN** the history tables exist alongside the data tables

#### Scenario: Existing database gains history tables without data loss
- **WHEN** the application opens a database that was created before versioning existed and that contains projects and line items
- **THEN** the history tables are added and all previously stored data is still present and unchanged

### Requirement: Version every data change including deletions
The system SHALL record every insert, update, and delete of projects, line
items, CBS templates, and CBS entries in the history tables, with one
transaction entry per committed change set, so that the full history of
each data row — including its deletion — can be traced.

#### Scenario: Creating a project is versioned
- **WHEN** the user creates a project
- **THEN** a history entry for the project exists, linked to a transaction entry

#### Scenario: Updating a line item records a new version
- **WHEN** the user edits a line item's description, quantity, or price
- **THEN** the history table holds the previous version and the new version of the line item

#### Scenario: Deleting data is versioned
- **WHEN** the user deletes a project, line item, template, or CBS entry
- **THEN** the deletion is recorded in the entity's history table

#### Scenario: Reparenting on entry deletion is versioned
- **WHEN** the user deletes a CBS entry that has children
- **THEN** the children's reparenting to top level is recorded in the history table like any other update

#### Scenario: Restarting creates no spurious versions
- **WHEN** the application is restarted and the built-in template is re-synced from its seed
- **THEN** no new history entries are created for unchanged data
