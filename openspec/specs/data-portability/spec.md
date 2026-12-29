# data-portability Specification

## Purpose

Lets users back up, exchange, and reimport selected projects and CBS templates through a versioned, validated archive while preserving logical identity across installations.

## Requirements

### Requirement: Use an identified Pinke container
The system SHALL write every export as a `.pinke` container with an 18-byte header followed by a ZIP payload. The header SHALL contain the eight magic bytes `50 49 4e 4b 45 0d 0a 1a`, container version `1`, header length `18`, and an unsigned big-endian 64-bit payload length.

#### Scenario: Inspecting the container header
- **WHEN** a project or CBS template is exported
- **THEN** the file starts with magic bytes `50 49 4e 4b 45 0d 0a 1a`, followed by container version `1`, header length `18`, and the exact payload length, and the payload starts with the ZIP signature `50 4b 03 04`

#### Scenario: Rejecting an invalid container header
- **WHEN** the magic, container version, header length, or payload length is invalid, or bytes follow the declared payload
- **THEN** the import fails before any database write and explains the container validation error

#### Scenario: Rejecting a plain ZIP without a Pinke header
- **WHEN** the selected file is a standard ZIP archive without the Pinke magic bytes
- **THEN** the file is rejected as an unsupported container before any database write

### Requirement: Use a versioned JSON payload
The ZIP payload SHALL contain a `manifest.json` declaring format `pinke-export`, format version `1`, package kind, and exported object UUIDs, plus one UTF-8 JSON document per exported project or CBS template.

#### Scenario: Inspecting a project payload
- **WHEN** a project is exported with its CBS template
- **THEN** the ZIP payload contains `manifest.json`, `project.json`, and `cbs-template.json`, and the manifest identifies a project package, format version `1`, and both object UUIDs

#### Scenario: Inspecting a template payload
- **WHEN** a CBS template is exported on its own
- **THEN** the ZIP payload contains `manifest.json` and `cbs-template.json`, and the manifest identifies a template package and the template UUID

### Requirement: Export the selected project with its owned data
The system SHALL export the selected project with its metadata and all project-owned line items, allocations, subprojects, phases, exchange rates, and required currency/unit definitions and references. Unrelated projects and independent folder structures SHALL NOT be included.

#### Scenario: Exporting a complete project
- **WHEN** the user exports a selected project that has line items, allocations, subprojects, phases, and exchange rates
- **THEN** the project JSON contains all of those data and their internal references

#### Scenario: Excluding unrelated data
- **WHEN** other projects and folders exist in the same database
- **THEN** none of their independent data is added to the selected project's archive

#### Scenario: Including required supporting definitions
- **WHEN** the project uses custom currencies or units of measure
- **THEN** the archive includes the required currency and unit definitions as separate JSON documents so the target can recreate them by code

#### Scenario: Exporting without a project selection
- **WHEN** the user invokes project export without a selected or open project
- **THEN** no archive is created and a localized selection error is shown

### Requirement: Optionally include the assigned CBS template
During project export, the system SHALL ask whether the assigned CBS template shall be included. If accepted, the complete template SHALL be added as a separate JSON document; otherwise the project SHALL retain only the template's UUID reference.

#### Scenario: Including the template
- **WHEN** the user answers Yes to the template-inclusion question during project export
- **THEN** the archive also contains the assigned template's complete JSON document

#### Scenario: Excluding the template
- **WHEN** the user answers No to the template-inclusion question
- **THEN** the archive contains no template document and the project JSON retains only the assigned template UUID

#### Scenario: Cancelling the template question
- **WHEN** the user cancels the template-inclusion question
- **THEN** no archive is created and the project remains unchanged

### Requirement: Export the selected CBS template
The system SHALL export the selected CBS template with its UUID, name, built-in flag, and every entry's code, description, parent relationship, and position as JSON in a `.pinke` archive.

#### Scenario: Exporting a user template hierarchy
- **WHEN** the user exports a selected user template with parent and child entries
- **THEN** the template JSON preserves every entry, its parent relationship, and its sibling position

#### Scenario: Exporting without a template selection
- **WHEN** the user invokes template export without a selected or open CBS template
- **THEN** no archive is created and a localized selection error is shown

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

### Requirement: Validate archives and import atomically
The system SHALL validate the container header, manifest and manifest version, JSON types, UUIDs, required references, package kind, and uniqueness constraints before writing. Invalid, unsupported, or conflicting packages SHALL be rejected atomically with a localized error.

#### Scenario: Rejecting an unsupported archive
- **WHEN** the manifest is missing, malformed, or declares an unsupported format or version
- **THEN** the import fails before any database write and explains the validation error

#### Scenario: Rejecting broken references or duplicate identities
- **WHEN** the JSON contains a broken internal reference, an invalid UUID, or duplicate object identities
- **THEN** the complete import is rejected and existing data remains unchanged

#### Scenario: Rejecting a template-name conflict
- **WHEN** an unknown template UUID uses a name already assigned to a different local template UUID
- **THEN** the import is rejected rather than silently renaming or overwriting either template

#### Scenario: Rejecting the wrong package kind
- **WHEN** a template-only archive is offered to project import or a project archive is offered to template import
- **THEN** the package is rejected before any database write

#### Scenario: Rejecting an unavailable assigned template
- **WHEN** a project archive excludes its assigned template and that template UUID is unavailable in the target database
- **THEN** the import is rejected with guidance to import the template first or export the project with the template included

### Requirement: Protect the built-in template identity and seed
The system SHALL recognize the built-in SIA BKP template by its fixed UUID and SHALL NOT duplicate it or replace application-controlled seed content during import. The local built-in row — installed from the bundled example archive `examples/cbs templates/SIA-BKP.pinke` on first start — is the authoritative seed content: every archived entry whose code also exists locally SHALL match it (description, parent reference, and type when the archive carries one), and every mismatch SHALL be reported without changing local data. Archived codes without a local row SHALL be imported only when their codes and parent references are unambiguous; local codes missing from the archive SHALL be kept (the local row wins). When no built-in row exists yet, importing a built-in archive SHALL install the built-in template (fixed UUID, built-in flag, complete seed hierarchy, optionally into a target folder) instead of rejecting it.

#### Scenario: Installing the built-in template from an archive
- **WHEN** a template archive declares the built-in UUID and built-in flag but the target database has no built-in row yet
- **THEN** the built-in template is created with exactly the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5`, marked as built-in, with the complete imported entry hierarchy

#### Scenario: Importing a project with the built-in template included
- **WHEN** a project archive contains the built-in SIA BKP template with its fixed UUID
- **THEN** the project references the existing local built-in template and no second built-in template is created

#### Scenario: Reimporting identical built-in content
- **WHEN** a template archive contains the unchanged application-provided built-in content
- **THEN** the import succeeds as a no-op for the built-in template and preserves its fixed UUID

#### Scenario: Importing unambiguous user additions
- **WHEN** a built-in archive contains valid non-seed entries whose codes do not conflict with local user entries
- **THEN** those user entries are added while every application-controlled seed entry remains unchanged

#### Scenario: Reimporting an older archive that misses newer seed entries
- **WHEN** a built-in archive lacks entries that exist in the local built-in row
- **THEN** the import succeeds and the local built-in entries are kept unchanged

#### Scenario: Rejecting conflicting built-in content
- **WHEN** a template archive declares the built-in UUID but an entry with a locally existing code differs in description, parent reference, or type, or a user-entry conflict is ambiguous
- **THEN** the import reports a conflict and leaves the local built-in template and all other data unchanged

### Requirement: Preserve CBS entry types in portable containers
The system SHALL include each CBS entry's nullable type key in portable template JSON and preserve it during export and import. Archives without the optional type field SHALL remain readable as unassigned entries, while invalid type values SHALL be rejected before any database write.

#### Scenario: Round-tripping entry types
- **WHEN** a template with direct, indirect, reserves, and unassigned entries is exported and imported
- **THEN** every entry retains exactly its original type or unassigned state

#### Scenario: Reading an older archive
- **WHEN** a valid older template archive has no entry-type field
- **THEN** its custom entries import as unassigned and built-in seed synchronization can supply the bundled seed types

#### Scenario: Rejecting an invalid portable type
- **WHEN** an archive contains an entry type outside `direct`, `indirect`, `reserves`, or null
- **THEN** the complete import is rejected atomically and existing local data remains unchanged

#### Scenario: Protecting built-in seed type conflicts
- **WHEN** a built-in archive explicitly assigns a seed entry a type different from the protected local seed entry
- **THEN** the import is rejected as a built-in conflict without writes, while matching explicit types and older archives with no type field remain accepted
