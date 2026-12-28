# Spec Delta

## ADDED Requirements

### Requirement: Edit the unit of measure in the detail panel
The system SHALL show a "Unit of measure" combobox in the line-item detail
panel directly above the "Unit price" field. The combobox SHALL list the
configured units (displayed as "code (label)") followed by an empty
"no unit" entry; new line items SHALL default to "no unit", and an existing
line item's panel SHALL be prefilled with its stored unit. Activating Save
SHALL persist the picked unit on the line item (the empty entry clears
it), subject to the unit-exists rule.

#### Scenario: Picking a unit for a new line item
- **WHEN** the user opens the panel for a new line item, picks "h" in the "Unit of measure" combobox above the "Unit price" field, fills the other fields, and activates Save
- **THEN** the line item is stored with unit code "h"

#### Scenario: Editing an existing line item's unit
- **WHEN** the user selects a line-item row, changes the "Unit of measure" combobox to "pc", and activates Save
- **THEN** the line item is updated with unit code "pc"

#### Scenario: Clearing the unit
- **WHEN** the user changes the "Unit of measure" combobox of an existing item to the empty entry and activates Save
- **THEN** the line item's unit is cleared

#### Scenario: Prefilled panel
- **WHEN** the user selects a line item whose stored unit is "h"
- **THEN** the detail panel's "Unit of measure" combobox shows "h"
