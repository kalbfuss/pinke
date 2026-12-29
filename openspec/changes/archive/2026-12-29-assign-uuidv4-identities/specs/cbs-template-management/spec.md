# Spec Delta

## ADDED Requirements

### Requirement: Assign an immutable UUIDv4 to each user CBS template
The system SHALL assign every user-created CBS template a randomly generated canonical UUID version 4 string at creation. After initial assignment, application operations SHALL NOT change the template's UUID. Every existing user template without a UUID SHALL receive a random UUIDv4 during startup migration.

#### Scenario: Creating a user template
- **WHEN** a user or storage operation creates a CBS template
- **THEN** the template has a valid random UUIDv4 distinct from every other template UUID

#### Scenario: Renaming and reopening a user template
- **WHEN** the user template is renamed or the application restarts
- **THEN** the template keeps exactly the same UUID

#### Scenario: Migrating an existing user template
- **WHEN** startup opens a database whose user template row has no UUID
- **THEN** the row receives a random UUIDv4 once and keeps it on subsequent startups

### Requirement: Use a fixed UUIDv4 for the built-in SIA BKP template
The system SHALL assign the application-provided SIA BKP template the fixed canonical UUID version 4 string `437799a5-4f6b-4692-8bac-90b16c5961e5`, represented by the documented constant `BUILTIN_SIA_BKP_UUID`, in every database. The system SHALL NOT generate a database-local random UUID for this built-in template or change its UUID during renaming, restart, seed synchronization, or snapshot restore. At most one built-in CBS template SHALL exist.

#### Scenario: Creating the built-in template in independent databases
- **WHEN** two independent fresh databases each create the built-in SIA BKP template
- **THEN** both templates have exactly the UUID `437799a5-4f6b-4692-8bac-90b16c5961e5`

#### Scenario: Renaming, restarting, and synchronizing the built-in template
- **WHEN** the built-in template is renamed, the application restarts, or its seed entries are synchronized
- **THEN** the template keeps exactly the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5`

#### Scenario: Migrating an existing built-in template without a UUID
- **WHEN** startup opens a database whose built-in SIA BKP row has no UUID
- **THEN** the row receives the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5` once and keeps it on subsequent startups

#### Scenario: Rejecting a conflicting built-in UUID
- **WHEN** a built-in SIA BKP row has a nonempty UUID different from `437799a5-4f6b-4692-8bac-90b16c5961e5`
- **THEN** startup fails loudly and leaves the conflicting identity unchanged instead of regenerating or silently replacing it

#### Scenario: Rejecting duplicate built-in templates
- **WHEN** persistence contains or is asked to store more than one built-in CBS template
- **THEN** the conflict is rejected loudly rather than silently merging, deleting, or replacing either template
