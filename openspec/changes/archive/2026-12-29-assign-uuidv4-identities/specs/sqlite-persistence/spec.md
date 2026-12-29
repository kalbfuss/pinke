# Spec Delta

## ADDED Requirements

### Requirement: Persist unique UUIDv4 identities
The system SHALL store a canonical UUIDv4 string for every current project and CBS template, enforce uniqueness of `uuid` per entity table, and include the UUID in newly written history rows. The CBS template table SHALL also have a partial unique index on `is_builtin WHERE is_builtin = 1` so that at most one built-in template can exist. The built-in SIA BKP template SHALL use the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5` in every database.

#### Scenario: Identity survives a restart
- **WHEN** a project or CBS template is stored and the application restarts
- **THEN** the reloaded row returns exactly the same UUID

#### Scenario: Built-in identity matches across fresh databases
- **WHEN** two independent fresh databases are initialized
- **THEN** both built-in SIA BKP rows have exactly the UUID `437799a5-4f6b-4692-8bac-90b16c5961e5`

#### Scenario: Duplicate identity is rejected
- **WHEN** persistence is asked to store the same UUID twice in one entity table
- **THEN** the duplicate is rejected rather than silently replacing either identity

#### Scenario: Duplicate built-in template is rejected
- **WHEN** persistence is asked to store a second built-in CBS template, even with a different UUID
- **THEN** the partial unique index rejects the insert rather than permitting multiple built-in templates

#### Scenario: New history row carries identity
- **WHEN** a project or CBS template change is versioned
- **THEN** the new history row contains the same UUID as the current data row

### Requirement: Migrate existing rows to UUIDv4
The system SHALL add missing UUID storage to older databases and backfill current rows before creating unique indexes. Projects and user templates SHALL receive random UUIDv4 values; the built-in SIA BKP template SHALL receive `437799a5-4f6b-4692-8bac-90b16c5961e5`. Backfill SHALL be committed before index creation, and existing names and other data SHALL NOT change.

#### Scenario: Opening a database without UUID columns
- **WHEN** startup opens a database whose current project and template rows have no UUID storage
- **THEN** every project and user template receives a valid, distinct random UUIDv4, the built-in SIA BKP row receives `437799a5-4f6b-4692-8bac-90b16c5961e5`, and all unique indexes exist after the backfill

#### Scenario: Existing identities are validated before backfill
- **WHEN** startup finds an invalid nonempty UUID or duplicate existing identity
- **THEN** startup fails loudly before backfilling and leaves the existing values unchanged

#### Scenario: Backfill commits before index creation
- **WHEN** startup has assigned UUIDs to existing rows
- **THEN** the backfill is committed successfully before any missing unique index is created

#### Scenario: Reopening a migrated database
- **WHEN** the migrated database is opened again
- **THEN** all UUIDs remain unchanged and no additional backfill occurs

#### Scenario: Conflicting built-in UUID blocks migration
- **WHEN** startup finds a built-in SIA BKP row whose nonempty UUID differs from `437799a5-4f6b-4692-8bac-90b16c5961e5`
- **THEN** startup fails loudly before backfilling and leaves the conflicting UUID unchanged

#### Scenario: Duplicate built-in rows block migration
- **WHEN** startup finds more than one existing built-in CBS template row
- **THEN** startup fails loudly before backfilling rather than merging, deleting, or rewriting either row

### Requirement: Preserve UUIDs across snapshots and restores
The system SHALL include project and template UUIDs in snapshots and SHALL reuse the recorded values on restore instead of generating replacements. A restore SHALL NOT introduce a built-in SIA BKP UUID that conflicts with `437799a5-4f6b-4692-8bac-90b16c5961e5` or a second built-in template.

#### Scenario: Undoing and redoing an edit
- **WHEN** a project or template edit is undone and redone
- **THEN** every restored version keeps the entity's original UUID

#### Scenario: Restoring a deleted or copied row
- **WHEN** a delete or intentional copy is undone and redone
- **THEN** a reinserted row reuses its recorded UUID rather than receiving a new one

#### Scenario: Restoring the built-in template
- **WHEN** a snapshot containing the built-in SIA BKP template is restored
- **THEN** the restored row reuses exactly `437799a5-4f6b-4692-8bac-90b16c5961e5` and remains the only built-in template
