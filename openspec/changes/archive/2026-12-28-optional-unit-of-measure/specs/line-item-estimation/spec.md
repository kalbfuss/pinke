# Spec Delta

## ADDED Requirements

### Requirement: Optional use of the unit of measure per line item
The system SHALL store a boolean ``use_unit`` on every line item (default
true). The line-item detail panel SHALL show a "Use unit of measure"
checkbox directly above the "Unit of measure" combobox; new line items
SHALL default to checked. Unchecking the checkbox SHALL gray out and lock
the "Unit of measure" combobox and the "Unit price" field (their values
stay but cannot be edited); checking it again SHALL re-enable them.

#### Scenario: Locking the unit fields
- **WHEN** the user unchecks "Use unit of measure" in the detail panel
- **THEN** the "Unit of measure" combobox and the "Unit price" field are disabled (grayed out, not editable) and the allocation table's quantity column is headed "Cost in local currency"

#### Scenario: Re-enabling
- **WHEN** the user checks "Use unit of measure" again
- **THEN** the combobox and the price field are editable again and the allocation table's column is headed "Quantity" again

### Requirement: Direct cost entry when the unit of measure is deactivated
When ``use_unit`` is false, the allocation table's quantity column SHALL
accept the cost in the item's local currency directly (any sign, so credits
are possible); the row's "Total in local currency" SHALL be that amount
and "Total" SHALL convert it into the project's primary currency. The line
item's total SHALL be the sum of the entered costs (no multiplication with
a unit price), and the items tree SHALL show "-" in the Qty and Unit price
columns of such an item while its total columns show the amount. When
``use_unit`` is true, quantity x unit price SHALL apply as before.

#### Scenario: Entering a direct cost
- **WHEN** the user unchecks "Use unit of measure", enters 200.00 in the "Cost in local currency" column of an allocation row, and activates Save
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
