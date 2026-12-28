## MODIFIED Requirements

### Requirement: Show both totals in the line-item tree
The line-item tree SHALL have the additional columns Currency and
"Total in local currency" (the line item's own currency), plus the dynamic
"Grand total" column as the last column on the far right carrying the
converted total in the project's primary currency (the former static "Total"
column is removed as redundant). Item rows SHALL show their currency
code, their total in the item's currency (a zero total SHALL be shown as
"-"), and the converted total in the "Grand total" column. Aggregation
SHALL happen exclusively over the converted totals in the project's primary
currency; entry rows SHALL show "-" in the "Total in local currency" column.

#### Scenario: Entry rows aggregate in the project currency only
- **WHEN** a CBS entry row has line items in different currencies in its subtree
- **THEN** the entry row shows the sum of the converted totals in the "Grand total" column and shows "-" in the "Total in local currency" column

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
(one band per phase, spanning the phase's columns), painted exactly like the
tree's own header row (the same lighter gray as the other column captions,
via the style's header-section painting); the second level is, inside each
phase group, one column per configured subproject, each column headed with
its subproject's name. After all subproject columns of a phase SHALL follow
a "Total" column for that phase, and the last column on the far right SHALL
always be the "Grand total" (also for projects without phases/subprojects).
A column of the pair (phase, subproject) SHALL show the line item's converted
allocation total for exactly that combination, or "-" when there is none; the
phase "Total" column SHALL sum all of the phase's allocations (shown as "-"
when zero); the "Grand total" column SHALL sum all of the item's
allocations (shown as "-" when zero). Entry rows SHALL aggregate each group
column over their child rows. Each phase span in the band SHALL carry an
MS-Excel-style boxed toggle button aligned to the RIGHT edge of the span (the
phase boundary, 4 px margin) — "[-]" while the phase is expanded (click
collapses it), "[+]" while collapsed (click expands it). While a phase is
collapsed, only its "Total" column of that group SHALL be shown, and no gap
SHALL appear in the table (the phase's subproject columns are removed from
the layout, the remaining columns shift left seamlessly, and the band spans
stay aligned with the header sections). The phase "Total" columns and the
"Grand total" column SHALL be rendered in bold, the "Total" columns
additionally in italic (header and cells).

#### Scenario: Grouped columns with grand totals
- **WHEN** the project has phases and subprojects and the line-item tree is shown
- **THEN** the tree header shows a phase band above the column headers painted like the header row (same gray), each phase group contains one column per subproject headed with the subproject's name followed by the phase's "Total" column, the last column is the "Grand total", entry rows aggregate the group columns over their subtree, and item rows show their allocated totals in the matching (phase, subproject) column ("-" where a combination has no cost)

#### Scenario: Phase group collapsed and expanded
- **WHEN** the user clicks a phase's band span (or its [-]/[+] button at the span's right edge)
- **THEN** the phase's subproject columns disappear and only its "Total" column of the group remains shown, the band span shrinks to it and stays aligned with the header (no gap), and the button shows "[+]"; clicking again expands the group, shows all its columns again, and the button shows "[-]"

#### Scenario: Total columns are bold, phase totals also italic
- **WHEN** the line-item tree shows phase "Total" columns and the "Grand total" column
- **THEN** the headers and cells of these columns are bold, and the phase "Total" columns are additionally italic

#### Scenario: Missing or zero costs are shown as a dash
- **WHEN** the line-item tree shows a cost cell whose amount is zero or missing (a (phase, subproject) column without allocation, a zero phase "Total", a zero "Grand total", a zero "Total in local currency")
- **THEN** the cell shows "-" instead of an empty string or "0.00"
