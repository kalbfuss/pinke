# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Configure the line-item table columns
The system SHALL let users choose the visible columns in the items table
via a popup menu opened from the gear button at the header's right end,
directly under the button. The menu SHALL list the configurable line-item
columns as checkable entries; setting a checkmark shows the column, removing
it hides the column, and every change SHALL be applied immediately. The
menu SHALL NOT offer drag'n'drop reordering of its entries; the column
order is changed by dragging the header sections. The menu's size SHALL
adapt automatically to its content, with a sufficient margin around the
entry list, and its background SHALL be the same gray as the other
dialogs. The CBS code column SHALL always be visible and first and SHALL
NOT be configurable in the menu. The "Local total" column SHALL NOT be
listed in the menu (it keeps its stored, by default hidden, visibility).
The dynamic phase/subproject cost columns SHALL NOT be listed in the menu.
The visible columns and the column order SHALL be persisted in the
preferences and restored on the next start. The items table SHALL NOT have
a Details column and SHALL NOT have a static "Total" column (the
project-currency total lives in the dynamic "Grand total" column). Persisted
configurations naming removed columns SHALL be tolerated: unknown keys are
ignored.

#### Scenario: Hiding and reordering columns
- **WHEN** the user unchecks a column in the columns menu
- **THEN** the items table hides that column immediately and the configuration is stored and restored on the next start
- **WHEN** the user reorders the columns by dragging header sections
- **THEN** the items table shows the columns in the new order and the order is stored

#### Scenario: The menu does not reorder by drag'n'drop
- **WHEN** the user drags an entry in the columns menu
- **THEN** the entries do not move (the menu offers no drag'n'drop reordering)

#### Scenario: Menu size adapts to the content
- **WHEN** the columns menu is opened
- **THEN** the menu is as large as its entries need, with a sufficient margin around the list (no fixed minimum width or height)

#### Scenario: Menu background matches the dialogs
- **WHEN** the columns menu is opened
- **THEN** its background is the same gray as the other dialogs

#### Scenario: CBS code stays first
- **WHEN** the stored configuration does not contain the CBS code column or places it elsewhere
- **THEN** the CBS code column is still shown as the first column

#### Scenario: Group columns are not configurable in the menu
- **WHEN** the columns menu of the line-item table is opened
- **THEN** it lists only the configurable line-item columns: the CBS code entry is checked and not changeable, and the "Local total" and the phase/subproject cost columns are not listed

#### Scenario: Stored configuration names the removed Details column
- **WHEN** a persisted column configuration still contains the `details` key from before its removal
- **THEN** the key is ignored and the items table shows the remaining configured columns without error

#### Scenario: Stored configuration names the removed static Total column
- **WHEN** a persisted column configuration still contains the `total_default` key from before the static "Total" column was removed
- **THEN** the key is ignored and the items table shows the remaining configured columns; the project-currency total is shown in the "Grand total" column
