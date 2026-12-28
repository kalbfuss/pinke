# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Configure the line-item table columns
The system SHALL let users choose the visible columns and their order in
the items table via a popup menu opened from the gear button at the
header's right end, directly under the button. The menu SHALL list the
line-item columns as checkable entries; setting a checkmark shows the
column, and entries SHALL be reorderable by drag'n'drop with the mouse. The
CBS code column SHALL always be visible and first and SHALL NOT be
configurable in the menu. The dynamic phase/subproject cost columns SHALL
NOT be listed in the menu. The configuration SHALL be persisted in the
preferences and restored on the next start.

#### Scenario: Hiding and reordering columns
- **WHEN** the user unchecks a column or reorders an entry by drag'n'drop in the columns menu
- **THEN** the items table shows the chosen columns in the chosen order and the configuration is stored

#### Scenario: CBS code stays first
- **WHEN** the stored configuration does not contain the CBS code column or places it elsewhere
- **THEN** the CBS code column is still shown as the first column

#### Scenario: Group columns are not configurable in the menu
- **WHEN** the columns menu of the line-item table is opened
- **THEN** it lists only the line-item columns: the CBS code entry is checked and not changeable, and the phase/subproject cost columns are not listed

#### Scenario: Stored configuration names the removed Details column
- **WHEN** a persisted column configuration still contains the `details` key from before its removal
- **THEN** the key is ignored and the items table shows the remaining configured columns without error

#### Scenario: Stored configuration names the removed static Total column
- **WHEN** a persisted column configuration still contains the `total_default` key from before the static "Total" column was removed
- **THEN** the key is ignored and the items table shows the remaining configured columns; the project-currency total is shown in the "Grand total" column
