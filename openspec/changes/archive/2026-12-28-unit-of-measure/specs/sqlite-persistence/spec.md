# Spec Delta

## ADDED Requirements

### Requirement: Persist units of measure in a versioned table
The system SHALL store the configured units of measure in a new versioned
`units` table (unique `code`, `label`), included in snapshots and restores,
seeded with "h"/"Work hours" and "pc"/"Pieces" when empty, and migrated
into existing databases on startup. The line items table SHALL gain a
nullable `unit_code` column referencing a unit's code (NULL = no unit),
added to existing databases by the additive startup migration; existing line
items keep NULL (no unit).

#### Scenario: Fresh database schema
- **WHEN** a new database is created
- **THEN** the `units` and `units_version` tables exist and `line_items` has a nullable `unit_code` column

#### Scenario: Migration of an existing database
- **WHEN** an existing database without the units table and without `line_items.unit_code` is opened
- **THEN** the `units` table is created, seeded with "h" and "pc", the `unit_code` column is added, and existing line items have NULL

#### Scenario: Snapshot and restore cover units and unit codes
- **WHEN** units are added/edited/deleted or a line item's unit changes and a snapshot is restored
- **THEN** the units table and all line items' `unit_code` values return to the snapshotted state
