# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Show both totals in the line-item tree
The line-item tree SHALL have the additional columns Currency and
"Local total" (renamed from "Total in local currency"; the line item's own
currency), plus the dynamic "Grand total" column as the last column on the
far right carrying the converted total in the project's primary currency.
Item rows SHALL show their currency code, their total in the item's currency
(a zero total SHALL be shown as "-"), and the converted total in the "Grand
total" column. Aggregation SHALL happen exclusively over the converted totals
in the project's primary currency; entry rows SHALL show "-" in the
"Local total" column.

#### Scenario: Entry rows aggregate in the project currency only
- **WHEN** a CBS entry row has line items in different currencies in its subtree
- **THEN** the entry row shows the sum of the converted totals in the "Grand total" column and shows "-" in the "Local total" column

#### Scenario: Mixed-currency project
- **WHEN** a CHF project has a 100 EUR line item (buy 1.10) and a 50 CHF line item
- **THEN** the item rows show 100.00 € / 110.00 CHF and 50.00 CHF / 50.00 CHF in the local/"Grand total" columns, and the project total is 160.00 CHF

#### Scenario: Default column visibility
- **WHEN** the items tree is shown with no saved column configuration
- **THEN** the "Qty", "Unit price", and "Local total" columns are hidden and the "Grand total" column is visible

#### Scenario: Total column follows rate changes
- **WHEN** the user changes a buy price in the exchange-rate dialog of an open project
- **THEN** the "Grand total" column of the open project view shows the recomputed converted totals

#### Scenario: Items-tree header shows the renamed label
- **WHEN** the items tree is shown
- **THEN** the local-currency total column header reads "Local total"

### Requirement: Show computed totals in the line-item panel
The line-item detail panel's cost (allocation) table SHALL show the computed
local-currency total column and the project-currency "Total" column
according to the item's state (see scenarios). The visibility and labels
SHALL be recomputed whenever the item is shown, the "Use unit of measure"
checkbox is toggled, or the picked currency changes. The totals SHALL be
recomputed whenever Qty, Unit price, the picked currency, or the project's
exchange-rate table changes while the panel is open, and SHALL NOT be
editable fields.

#### Scenario: Totals follow Qty and Unit price edits
- **WHEN** the user edits Qty or Unit price in the line-item panel
- **THEN** the local total and "Total" cells show the recomputed values immediately

#### Scenario: Totals follow the picked currency
- **WHEN** the user picks a different currency in the panel
- **THEN** the local total is shown in that currency and "Total" uses its exchange rate

#### Scenario: Totals follow exchange-rate changes
- **WHEN** the user changes a buy price in the exchange-rates dialog while a line-item panel of the project is open
- **THEN** the panel's "Total" cell shows the recomputed converted total

#### Scenario: Fields are read-only
- **WHEN** the user tries to edit a total cell
- **THEN** the cell is read-only and does not accept input

#### Scenario: Same currency with unit of measure
- **WHEN** a line item uses a unit of measure and its currency is the project's currency
- **THEN** the cost table shows one total column labeled "Total" in the item's currency; the project-currency "Total" column is hidden

#### Scenario: Foreign currency with unit of measure
- **WHEN** a line item uses a unit of measure and its currency differs from the project's currency
- **THEN** the cost table shows a "Local total" column in the item's currency and a "Total" column with the converted amount in the project's currency

#### Scenario: Direct costs in the project currency
- **WHEN** a line item uses no unit of measure (direct costs) and its currency is the project's currency
- **THEN** both total columns are hidden; the cost appears in the quantity column

#### Scenario: Direct costs in a foreign currency
- **WHEN** a line item uses no unit of measure and its currency differs from the project's currency
- **THEN** the local-total column is hidden and only the converted "Total" column is shown

#### Scenario: Toggling unit of measure or currency updates the columns
- **WHEN** the user toggles "Use unit of measure" or picks another currency in an open line-item panel
- **THEN** the column visibility and labels are updated immediately
