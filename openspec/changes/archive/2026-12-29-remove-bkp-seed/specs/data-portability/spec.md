# data-portability Delta

## MODIFIED Requirements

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
