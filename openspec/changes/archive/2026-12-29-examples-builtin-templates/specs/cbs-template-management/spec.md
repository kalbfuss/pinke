# cbs-template-management Delta

## REMOVED Requirements

### Requirement: Seed the SIA BKP as a built-in template
The system SHALL create the SIA BKP template, marked as built-in, on first run when it does not exist yet, seeded with the full BKP code hierarchy as listed at https://edict.ch/de/bkp — main chapters, groups, trades, and sub-positions (codes such as `2`, `21`, `211`, `211.0`) with their official titles and parent links.

### Requirement: Synchronize the built-in template with the bundled BKP seed on startup
The system SHALL synchronize the built-in SIA BKP template with the bundled seed on every startup: entries missing from the database are added, seed entries carry the official title and parent link, and entries the user added on top of the seed are kept.

## ADDED Requirements

### Requirement: Import the bundled example templates on first start
The system SHALL ship the built-in CBS templates as `.pinke` template containers in the workspace folder `<workspace>/examples`. When the application starts with an empty database (no projects, no templates, and no folders), the system SHALL create a template folder named "Examples" in the CBS overview and import every `*.pinke` template container from that folder into it, sorted by filename. Non-template containers SHALL be skipped. On later starts (non-empty database) or when the examples folder is missing, the system SHALL NOT import anything. Currently the examples folder contains only the SIA BKP (`examples/SIA-BKP.pinke`).

#### Scenario: First launch on an empty database
- **WHEN** the application starts with a fresh, empty database and `<workspace>/examples` contains `SIA-BKP.pinke`
- **THEN** the template folder "Examples" exists and contains the SIA BKP template, marked as built-in with the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5` and the full BKP hierarchy (e.g. chapter `2` with group `21`, trade `211`, and sub-position `211.0` linked as parent and child)

#### Scenario: Second start does not re-import
- **WHEN** the application starts again on the now non-empty database
- **THEN** no additional folder or template is created and the existing "Examples" folder and its templates are unchanged

#### Scenario: Missing examples folder
- **WHEN** the application starts with an empty database but `<workspace>/examples` does not exist
- **THEN** no folder or template is created and the database stays empty

## MODIFIED Requirements

### Requirement: Use a fixed UUIDv4 for the built-in SIA BKP template
The system SHALL assign the application-provided SIA BKP template the fixed canonical UUID version 4 string `437799a5-4f6b-4692-8bac-90b16c5961e5`, represented by the documented constant `BUILTIN_SIA_BKP_UUID`, in every database. The system SHALL NOT generate a database-local random UUID for this built-in template or change its UUID during renaming, restart, example import, or snapshot restore. At most one built-in CBS template SHALL exist.

#### Scenario: Creating the built-in template in independent databases
- **WHEN** two independent fresh databases each import the built-in SIA BKP example
- **THEN** both templates have exactly the UUID `437799a5-4f6b-4692-8bac-90b16c5961e5`

#### Scenario: Renaming, restarting, and re-importing the built-in template
- **WHEN** the built-in template is renamed, the application restarts, or its example archive is imported again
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

### Requirement: Seed types in the built-in SIA BKP template
The system SHALL assign every entry of the built-in SIA BKP template using the documented BKP chapter and second-level group mapping, with group 58 and all its descendants assigned to `reserves`. The built-in example archive (`examples/SIA-BKP.pinke`) carries the mapped types, so installing the example on an empty database assigns every seed entry its type; startup does not modify seed types of an existing database.

#### Scenario: Fresh built-in template
- **WHEN** the built-in SIA BKP example is imported into an empty database
- **THEN** every seed entry has its mapped type, including direct building work, indirect fees and reserves group 58

#### Scenario: Representative group assignments
- **WHEN** the built-in seed is inspected
- **THEN** physical construction groups are direct, honorar and administrative groups are indirect, site overhead groups 12 and 13 are indirect, external infrastructure groups 05 and 06 are direct, and group 58 is reserves
