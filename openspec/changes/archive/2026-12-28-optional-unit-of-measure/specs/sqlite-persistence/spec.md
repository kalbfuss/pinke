# Spec Delta

## ADDED Requirements

### Requirement: Persist the use_unit flag on line items
The system SHALL store a NOT NULL boolean ``use_unit`` on every line item
(default true), added to existing databases by the additive startup
migration with existing rows backfilled to true. Snapshots and restores
SHALL include the flag, and copying a project SHALL copy it.

#### Scenario: Migration of an existing database
- **WHEN** an existing database without the ``use_unit`` column is opened
- **THEN** the column is added with default true and all existing line items have use_unit = true

#### Scenario: Snapshot and restore cover the flag
- **WHEN** a line item's use_unit is changed and a snapshot is restored
- **THEN** the flag returns to the snapshotted value
