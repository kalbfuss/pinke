# Spec Delta

## ADDED Requirements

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
