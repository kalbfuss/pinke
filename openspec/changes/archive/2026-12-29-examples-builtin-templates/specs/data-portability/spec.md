# data-portability Delta

## MODIFIED Requirements

### Requirement: Import objects by persistent UUID
The system SHALL import projects and user templates by UUID rather than name. For a matching UUID, the imported data SHALL replace the existing object's exportable data only after confirmation. An unknown UUID SHALL be imported with its recorded UUID, and database-local IDs SHALL be remapped.

#### Scenario: Reimporting a renamed project
- **WHEN** the user confirms import of a project whose UUID exists locally but whose name differs
- **THEN** the existing project is updated from the archive, keeps exactly the same UUID, and its previous exportable owned data is replaced by the imported set

#### Scenario: Cancelling an update
- **WHEN** the user cancels confirmation for an object whose UUID already exists
- **THEN** no local data changes

#### Scenario: Importing an unknown template UUID
- **WHEN** a valid template archive contains a UUID not present locally
- **THEN** the template is created with exactly the recorded UUID and its complete entry hierarchy

#### Scenario: Remapping local references
- **WHEN** imported numeric IDs differ from the IDs assigned in the target database
- **THEN** all parent, project, template, line-item, allocation, subproject, phase, and rate references are remapped to the new local IDs

#### Scenario: Assigning folder context
- **WHEN** a new project is imported while a target folder is selected
- **THEN** the project is appended to that folder, or to the top level when no folder is selected; updating an existing project preserves its current folder and position
- **WHEN** a new template is imported with a target template folder
- **THEN** the template is appended to that folder, or to the top level when no folder is given; updating an existing template preserves its current folder and position

### Requirement: Protect the built-in template identity and seed
The system SHALL recognize the built-in SIA BKP template by its fixed UUID and SHALL NOT duplicate it or replace application-controlled seed content during import. Non-seed user entries SHALL be imported only when their codes and parent references are unambiguous; every conflict SHALL be reported without changing local data. When no built-in row exists yet, importing a built-in archive SHALL install the built-in template (fixed UUID, built-in flag, complete seed hierarchy, optionally into a target folder) instead of rejecting it.

#### Scenario: Importing a project with the built-in template included
- **WHEN** a project archive contains the built-in SIA BKP template with its fixed UUID
- **THEN** the project references the existing local built-in template and no second built-in template is created

#### Scenario: Installing the built-in template from an archive
- **WHEN** a template archive declares the built-in UUID and built-in flag but the target database has no built-in row yet
- **THEN** the built-in template is created with exactly the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5`, marked as built-in, with the complete imported entry hierarchy

#### Scenario: Reimporting identical built-in content
- **WHEN** a template archive contains the unchanged application-provided built-in content
- **THEN** the import succeeds as a no-op for the built-in template and preserves its fixed UUID

#### Scenario: Importing unambiguous user additions
- **WHEN** a built-in archive contains valid non-seed entries whose codes do not conflict with local user entries
- **THEN** those user entries are added while every application-controlled seed entry remains unchanged

#### Scenario: Rejecting conflicting built-in content
- **WHEN** a template archive declares the built-in UUID but contains different application-controlled seed content or ambiguous user-entry conflicts
- **THEN** the import reports a conflict and leaves the local built-in template and all other data unchanged
