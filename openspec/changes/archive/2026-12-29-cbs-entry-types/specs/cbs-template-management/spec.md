# Spec Delta

## ADDED Requirements

### Requirement: Assign a type to a CBS entry
The system SHALL allow each CBS entry to have an optional type of `direct`, `indirect`, or `reserves`, edited in the existing entry detail panel and displayed with the localized labels `Direkt`, `Indirekt`, and `Reserven`. Custom and legacy entries SHALL remain unassigned until the user selects a type.

#### Scenario: Assigning and changing a type
- **WHEN** the user selects a CBS entry, chooses `Indirekt` in the detail panel, and saves
- **THEN** the entry retains the `indirect` type and displays `Indirekt` after reopening

#### Scenario: Leaving a custom entry unassigned
- **WHEN** the user creates or edits a custom entry without choosing a type
- **THEN** the entry is saved with no type and no type label is shown

### Requirement: Seed types in the built-in SIA BKP template
The system SHALL assign every entry of the built-in SIA BKP template using the documented BKP chapter and second-level group mapping, with group 58 and all its descendants assigned to `reserves`. Startup synchronization SHALL fill missing seed types without changing user-added entries.

#### Scenario: Fresh built-in template
- **WHEN** a fresh database initializes the built-in SIA BKP template
- **THEN** every seed entry has its mapped type, including direct building work, indirect fees and reserves group 58

#### Scenario: Representative group assignments
- **WHEN** the built-in seed is inspected
- **THEN** physical construction groups are direct, honorar and administrative groups are indirect, site overhead groups 12 and 13 are indirect, external infrastructure groups 05 and 06 are direct, and group 58 is reserves

#### Scenario: Upgrading an existing built-in template
- **WHEN** startup opens a database whose seed entries have no type
- **THEN** the missing seed types are filled from the bundled mapping and user-added entries keep their existing type or unassigned state
