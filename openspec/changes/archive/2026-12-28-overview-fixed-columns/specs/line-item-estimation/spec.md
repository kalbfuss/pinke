# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Fixed columns of the line-item table
The items table SHALL show exactly the CBS code and the Description column
(of the static columns), plus the dynamic phase/subproject cost columns
including the "Grand total" column. The "Qty", "Unit price", "Local total",
and "Currency" columns SHALL always be hidden. There SHALL be no button,
menu, or dialog to configure the visible columns of the items table (no gear
symbol in its header), and its column order SHALL NOT be changeable (the
header sections are not movable). A persisted column configuration for
the items table SHALL be ignored: the fixed columns are shown regardless of
stored settings. (The project overview's columns are fixed as well — see
project-management.)

#### Scenario: Fixed visible columns
- **WHEN** the items tree is shown
- **THEN** only the CBS code and Description columns (plus the dynamic group cost columns) are visible; "Qty", "Unit price", "Local total", and "Currency" are hidden

#### Scenario: No columns configuration UI
- **WHEN** the items tree header is shown
- **THEN** it has no gear button, and no popup menu or dialog for column visibility can be opened from it

#### Scenario: Stored configuration is ignored
- **WHEN** a persisted column configuration exists for the items table (including removed keys such as `details` or `total_default`)
- **THEN** it is ignored without error and the items table shows the fixed columns
