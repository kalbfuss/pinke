# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Show both totals in the line-item tree
The line-item tree SHALL have the additional columns Currency,
"Total in local currency" (the line item's own currency), and "Total"
(the project's primary currency). Item rows SHALL show their currency
code, their total in the item's currency, and the converted total in the
project currency. Aggregation SHALL happen exclusively over the converted
totals in the project's primary currency.

#### Scenario: Entry rows aggregate in the project currency only
- **WHEN** a CBS entry row has line items in different currencies in its subtree
- **THEN** the entry row shows the sum of the converted totals in the "Total" column and leaves the "Total in local currency" column empty

#### Scenario: Mixed-currency project
- **WHEN** a CHF project has a 100 EUR line item (buy 1.10) and a 50 CHF line item
- **THEN** the item rows show 100.00 € / 110.00 CHF and 50.00 CHF / 50.00 CHF, and the project total is 160.00 CHF

#### Scenario: Default column visibility
- **WHEN** the items tree is shown with no saved column configuration
- **THEN** the "Qty", "Unit price", and "Total in local currency" columns are hidden and the "Total" column is visible

#### Scenario: Total column follows rate changes
- **WHEN** the user changes a buy price in the exchange-rate dialog of an open project
- **THEN** the "Total" column of the open project view shows the recomputed converted totals
