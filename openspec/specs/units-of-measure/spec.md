# units-of-measure Specification

## Purpose

Lets users configure the units of measure (Mengeneinheiten) available for
line items — each with a short unique code and a label — in the Preferences
dialog, seeded with "h" (Work hours), "pc" (Pieces), "m3" (Volume), "m2"
("Area"), "m" (Length), and "kg" (Mass) on first start.

## Requirements

### Requirement: Configure units of measure in the Preferences dialog
The system SHALL offer a "Units of measure" tab in the Preferences dialog
listing every configured unit with its code and label, with actions to add,
edit, and delete units. Each unit SHALL have a non-empty unique code and
an optional label; the code is immutable once created (changing it means
delete + re-add). Deleting a unit SHALL ask for confirmation and SHALL be
rejected with an error message when line items still reference its code.

#### Scenario: Viewing the seeded units
- **WHEN** the user opens the "Units of measure" tab of the Preferences dialog on a fresh database
- **THEN** "h"/"Work hours", "pc"/"Pieces", "m3"/"Volume", "m2"/"Area", "m"/"Length", and "kg"/"Mass" are listed

#### Scenario: Adding a unit
- **WHEN** the user adds a unit with a new code and a label
- **THEN** the unit is stored and appears in the units list

#### Scenario: Rejecting an empty or duplicate code
- **WHEN** the user saves a unit with an empty code or a code that already exists
- **THEN** no unit is stored and an error message is shown

#### Scenario: Deleting a unit in use
- **WHEN** the user deletes a unit that at least one line item references
- **THEN** the deletion is rejected with an error message and the unit remains

#### Scenario: Editing a unit's label
- **WHEN** the user edits a unit's label and saves
- **THEN** the label is updated and the code stays unchanged

### Requirement: Seed the built-in units on first start
The system SHALL seed the units table with "h" ("Work hours"), "pc"
("Pieces"), "m3" ("Volume"), "m2" ("Area"), "m" ("Length"), and "kg"
("Mass") when it is empty (fresh database), and SHALL leave an existing
table untouched. Seed labels are English source texts translated through
the active interface language.

#### Scenario: Fresh database
- **WHEN** the application starts on a new database
- **THEN** the units table contains exactly "h"/"Work hours", "pc"/"Pieces", "m3"/"Volume", "m2"/"Area", "m"/"Length", and "kg"/"Mass"

#### Scenario: Existing database
- **WHEN** the application starts on a database whose units table is not empty
- **THEN** no seed units are added or overwritten

### Requirement: Store the unit of measure on each line item
The system SHALL store an optional unit code on every line item: empty/NULL
means "no unit", any other value SHALL reference an existing configured
unit. Assigning an unknown unit code SHALL be rejected with an error
message. Copying a project SHALL copy its line items' unit codes.

#### Scenario: Assigning a unit
- **WHEN** a line item is saved with the unit "h"
- **THEN** the line item is stored with unit code "h"

#### Scenario: Rejecting an unknown unit
- **WHEN** a line item is saved with a unit code that is not configured
- **THEN** the line item is not changed and an error message is shown

#### Scenario: Clearing the unit
- **WHEN** a line item with a unit is saved with the empty "no unit" entry
- **THEN** the line item's unit is cleared
