# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Optional use of the unit of measure per line item
The system SHALL store a boolean ``use_unit`` on every line item (default
true). The line-item detail panel SHALL show a "Use unit of measure"
checkbox directly above the "Unit of measure" combobox; new line items
SHALL default to checked. Unchecking the checkbox SHALL gray out and lock
the "Unit of measure" combobox and the "Unit price" field (their values
stay but cannot be edited); checking it again SHALL re-enable them.

#### Scenario: Locking the unit fields
- **WHEN** the user unchecks "Use unit of measure" in the detail panel
- **THEN** the "Unit of measure" combobox and the "Unit price" field are disabled (grayed out, not editable) and the allocation table's cost column is headed "Total" when the item's currency is the project's currency, otherwise "Local total"

#### Scenario: Re-enabling
- **WHEN** the user checks "Use unit of measure" again
- **THEN** the combobox and the price field are editable again and the allocation table's column is headed "Quantity" again

### Requirement: Direct cost entry when the unit of measure is deactivated
When ``use_unit`` is false, the allocation table's quantity column SHALL
accept the cost in the item's local currency directly (any sign, so credits
are possible); the row's "Local total" SHALL be that amount
and "Total" SHALL convert it into the project's primary currency. The line
item's total SHALL be the sum of the entered costs (no multiplication with
a unit price), and the items tree SHALL show "-" in the Qty and Unit price
columns of such an item while its total columns show the amount. When
``use_unit`` is true, quantity x unit price SHALL apply as before. The
quantity/cost column SHALL be headed "Total" when the item's currency is the
project's primary currency, and "Local total" when it differs.

In direct-cost mode, the entered costs SHALL be displayed with the item's
currency appended (display only — editing keeps the raw number), and the
last row's cost cell SHALL show the computed grand total of the entered costs,
also with the currency appended.

#### Scenario: Entering a direct cost
- **WHEN** the user unchecks "Use unit of measure", enters 200.00 in the cost column of an allocation row, and activates Save
- **THEN** the line item is stored with use_unit false and its total is 200.00 in the item's currency

#### Scenario: Direct credit
- **WHEN** the user enters -50.00 as a direct cost with the unit of measure deactivated and activates Save
- **THEN** the line item's total is -50.00

#### Scenario: Quantity x unit price when activated
- **WHEN** the user keeps "Use unit of measure" checked, enters quantity 8 and unit price 120.00, and activates Save
- **THEN** the line item's total is 960.00 as before

#### Scenario: Tree row of a direct-cost item
- **WHEN** a line item with use_unit false is shown in the items tree
- **THEN** its Qty and Unit price cells show "-" and its total cells show the direct amount

#### Scenario: Direct cost column label matches the project currency
- **WHEN** the unit of measure is deactivated and the item's currency is the project's currency
- **THEN** the cost input column is headed "Total"

#### Scenario: Direct cost column label in a foreign currency
- **WHEN** the unit of measure is deactivated and the item's currency differs from the project's currency
- **THEN** the cost input column is headed "Local total"

#### Scenario: Grand total in the cost column's last cell
- **WHEN** direct costs are entered in several allocation rows with the unit of measure deactivated
- **THEN** the last row's cost cell shows the sum of the entered costs with the item's currency appended, in both the project-currency and the foreign-currency case

#### Scenario: Costs display with the currency, editing stays raw
- **WHEN** a direct cost is entered in a cost cell with the unit of measure deactivated
- **THEN** the cell displays the amount with the item's currency appended, and opening the editor shows the raw number without the currency
