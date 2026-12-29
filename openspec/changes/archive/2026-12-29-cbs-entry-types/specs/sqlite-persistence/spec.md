# Spec Delta

## ADDED Requirements

### Requirement: Persist CBS entry types
The system SHALL store a nullable type key of `direct`, `indirect`, or `reserves` for every row in `cbs_entries`, include it in snapshots and version history, and reload it on startup. Missing columns in older databases SHALL be added additively without changing existing entry data.

#### Scenario: Type survives a restart
- **WHEN** a user assigns a type to a CBS entry and reopens the database
- **THEN** the entry returns with exactly the same type key

#### Scenario: Snapshot and history preserve the type
- **WHEN** an entry type is changed and the change is undone or inspected in history
- **THEN** the previous and new type values are preserved with their respective row versions

#### Scenario: Migrating an older database
- **WHEN** startup opens a database without the entry-type column
- **THEN** the column is added, custom entries remain unassigned, and built-in seed entries receive their mapped types without losing codes, descriptions, parents, or positions

#### Scenario: Rejecting an invalid type
- **WHEN** persistence receives a type other than `direct`, `indirect`, `reserves`, or null
- **THEN** the write is rejected and the stored entry remains unchanged
