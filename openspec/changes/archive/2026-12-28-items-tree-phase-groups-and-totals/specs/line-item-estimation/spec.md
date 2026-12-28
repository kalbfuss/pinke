## MODIFIED Requirements

### Requirement: Configure the line-item table columns
The system SHALL let users choose the visible columns and their order in
the items table via the Columns dialog opened from a gear button at the
header's right end, oriented at the project overview's column
configuration. The CBS code column SHALL always be visible and first. The
configuration SHALL be persisted in the preferences and restored on the
next start. The items table SHALL NOT have a Details column and SHALL NOT
have a static "Total" column (the project-currency total lives in the
dynamic "Grand total" column). Persisted configurations naming removed
columns SHALL be tolerated: unknown keys are ignored.

#### Scenario: Hiding and reordering columns
- **WHEN** the user unchecks a column or moves a row in the Columns dialog and accepts
- **THEN** the items table shows the chosen columns in the chosen order and the configuration is stored

#### Scenario: CBS code stays first
- **WHEN** the stored configuration does not contain the CBS code column or places it elsewhere
- **THEN** the CBS code column is still shown as the first column

#### Scenario: Stored configuration names the removed Details column
- **WHEN** a persisted column configuration still contains the `details` key from before its removal
- **THEN** the key is ignored and the items table shows the remaining configured columns without error

#### Scenario: Stored configuration names the removed static Total column
- **WHEN** a persisted column configuration still contains the `total_default` key from before the static "Total" column was removed
- **THEN** the key is ignored and the items table shows the remaining configured columns; the project-currency total is shown in the "Grand total" column

### Requirement: Show both totals in the line-item tree
The line-item tree SHALL have the additional columns Currency and
"Total in local currency" (the line item's own currency), plus the dynamic
"Grand total" column as the last column on the far right carrying the
converted total in the project's primary currency (the former static "Total"
column is removed as redundant). Item rows SHALL show their currency
code, their total in the item's currency, and the converted total in the
"Grand total" column. Aggregation SHALL happen exclusively over the
converted totals in the project's primary currency.

#### Scenario: Entry rows aggregate in the project currency only
- **WHEN** a CBS entry row has line items in different currencies in its subtree
- **THEN** the entry row shows the sum of the converted totals in the "Grand total" column and leaves the "Total in local currency" column empty

#### Scenario: Mixed-currency project
- **WHEN** a CHF project has a 100 EUR line item (buy 1.10) and a 50 CHF line item
- **THEN** the item rows show 100.00 € / 110.00 CHF and 50.00 CHF / 50.00 CHF in the local/"Grand total" columns, and the project total is 160.00 CHF

#### Scenario: Default column visibility
- **WHEN** the items tree is shown with no saved column configuration
- **THEN** the "Qty", "Unit price", and "Total in local currency" columns are hidden and the "Grand total" column is visible

#### Scenario: Total column follows rate changes
- **WHEN** the user changes a buy price in the exchange-rate dialog of an open project
- **THEN** the "Grand total" column of the open project view shows the recomputed converted totals

### Requirement: Show project-currency costs grouped by phase and subproject in the line-item tree
The line-item tree SHALL show, after its static columns, the costs in the
project's currency grouped in two levels: the first level groups the columns
by "Project phase" and is shown as a labeled band above the column headers
(one band per phase, spanning the phase's columns), painted with the same
background color as the other captions (the window background, not a darker
gray); the second level is, inside each phase group, one column per
configured subproject, each column headed with its subproject's name. After
all subproject columns of a phase SHALL follow a "Total" column for that
phase, and the last column on the far right SHALL always be the "Grand
total" (also for projects without phases/subprojects). A column of the pair
(phase, subproject) SHALL show the line item's converted allocation total for
exactly that combination; the phase "Total" column SHALL sum all of the
phase's allocations (any subproject); the "Grand total" column SHALL sum all
of the item's allocations. Entry rows SHALL aggregate each group column over
their child rows. Each phase group SHALL be collapsible and expandable by
clicking its band span; while a phase is collapsed, only its "Total" column
of that group SHALL be shown (the band span shrinks to it). The phase "Total"
columns and the "Grand total" column SHALL be rendered in bold, the "Total"
columns additionally in italic (header and cells).

#### Scenario: Grouped columns with grand totals
- **WHEN** the project has phases and subprojects and the line-item tree is shown
- **THEN** the tree header shows a phase band above the column headers in the window background color, each phase group contains one column per subproject headed with the subproject's name followed by the phase's "Total" column, the last column is the "Grand total", entry rows aggregate the group columns over their subtree, and item rows show their allocated totals in the matching (phase, subproject) column

#### Scenario: Phase group collapsed and expanded
- **WHEN** the user clicks a phase's band span
- **THEN** the phase's subproject columns are hidden and only its "Total" column of the group remains shown (the band span shrinks to it); clicking the span again expands the group and shows all its columns again

#### Scenario: Total columns are bold, phase totals also italic
- **WHEN** the line-item tree shows phase "Total" columns and the "Grand total" column
- **THEN** the headers and cells of these columns are bold, and the phase "Total" columns are additionally italic
