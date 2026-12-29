# Spec Delta

## ADDED Requirements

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
