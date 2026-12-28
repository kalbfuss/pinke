# line-item-estimation Delta

## REMOVED Requirements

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

## ADDED Requirements

### Requirement: Fixed columns of the line-item table
The items table SHALL show exactly the CBS code and the Description column
(of the static columns), plus the dynamic phase/subproject cost columns
including the "Grand total" column. The "Qty", "Unit price", "Local total",
and "Currency" columns SHALL always be hidden. There SHALL be no button,
menu, or dialog to configure the visible columns of the items table (no gear
symbol in its header), and its column order SHALL NOT be changeable (the
header sections are not movable). A persisted column configuration for
the items table SHALL be ignored: the fixed columns are shown regardless of
stored settings. (The project overview keeps its configurable columns.)

#### Scenario: Fixed visible columns
- **WHEN** the items tree is shown
- **THEN** only the CBS code and Description columns (plus the dynamic group cost columns) are visible; "Qty", "Unit price", "Local total", and "Currency" are hidden

#### Scenario: No columns configuration UI
- **WHEN** the items tree header is shown
- **THEN** it has no gear button, and no popup menu or dialog for column visibility can be opened from it

#### Scenario: Stored configuration is ignored
- **WHEN** a persisted column configuration exists for the items table (including removed keys such as `details` or `total_default`)
- **THEN** it is ignored without error and the items table shows the fixed columns

## MODIFIED Requirements

### Requirement: Show both totals in the line-item tree
The line-item tree SHALL have the additional columns Currency and
"Local total" (the line item's own currency, both always hidden — see the
fixed-columns requirement), plus the dynamic
"Grand total" column as the last column on the far right carrying the
converted total in the project's primary currency (the former static "Total"
column is removed as redundant). Item rows SHALL show their currency
code, their total in the item's currency (a zero total SHALL be shown as
"-"), and the converted total in the "Grand total" column. Aggregation
SHALL happen exclusively over the converted totals in the project's primary
currency; entry rows SHALL show "-" in the "Local total" column.

#### Scenario: Entry rows aggregate in the project currency only
- **WHEN** a CBS entry row has line items in different currencies in its subtree
- **THEN** the entry row shows the sum of the converted totals in the "Grand total" column and shows "-" in the "Local total" column

#### Scenario: Mixed-currency project
- **WHEN** a CHF project has a 100 EUR line item (buy 1.10) and a 50 CHF line item
- **THEN** the item rows show 100.00 € / 110.00 CHF and 50.00 CHF / 50.00 CHF in the local/"Grand total" columns, and the project total is 160.00 CHF

#### Scenario: Default column visibility
- **WHEN** the items tree is shown
- **THEN** the "Qty", "Unit price", "Local total", and "Currency" columns are hidden and the group columns including the "Grand total" column are visible

#### Scenario: Total column follows rate changes
- **WHEN** the user changes a buy price in the exchange-rate dialog of an open project
- **THEN** the "Grand total" column of the open project view shows the recomputed converted totals

#### Scenario: Items-tree header shows the renamed label
- **WHEN** the items tree is shown
- **THEN** the local-currency total column header reads "Local total"

### Requirement: Dynamic group columns stay out of the persisted column configuration
The items tree's dynamic group columns (the phase/subproject columns appended
beyond the configured columns) SHALL take part in the automatic layout but SHALL
NOT be persisted in the column width settings (the items tree's order is fixed,
so no order setting exists for it), and they SHALL NOT
break capturing, saving, or restoring the configured columns' widths.

#### Scenario: Group columns with persisted column settings
- **WHEN** the items tree shows dynamic group columns and persisted column widths exist
- **THEN** opening the project, dragging a configured column, and saving a line item all work without error, the tree shows its rows, and the persisted widths contain only the configured columns
