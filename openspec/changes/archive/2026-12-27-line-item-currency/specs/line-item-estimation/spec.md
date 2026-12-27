# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Add a line item with valid values
The system SHALL add a line item only when it has a quantity greater than
zero, a unit price of any sign (a negative unit price is a credit /
Gutschrift), and a CBS code matching a lowest-level (childless) entry of
the project's CBS template; the Details text SHALL be optional. Line items
are captured in the detail panel beside the items tree, opened in create
mode by the Add item toolbar action.

#### Scenario: Adding a valid line item
- **WHEN** the user fills the detail panel with an optional Details text, a positive quantity, a unit price, and the CBS code of a lowest-level entry from the project's template, then activates Save
- **THEN** the line item is added to the project with that code and shown in the project's line-item tree

#### Scenario: Adding without Details
- **WHEN** the user saves the detail panel with an empty Details text but otherwise valid values
- **THEN** the line item is added with an empty Details text

#### Scenario: Rejecting invalid values
- **WHEN** the user activates Save with a quantity of zero or less or no CBS code
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Rejecting a CBS code outside the template
- **WHEN** the user activates Save with a CBS code that is not an entry of the project's template
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Rejecting a CBS code of a higher level
- **WHEN** the user activates Save with a CBS code that belongs to an entry which has child entries
- **THEN** the line item is not added and an error message is shown in the panel

#### Scenario: Entering a credit
- **WHEN** the user saves a line item with quantity 1 and unit price -50.00
- **THEN** the line item is stored with the negative unit price and its total is -50.00

### Requirement: Edit an existing line item
The system SHALL allow editing the Details text, quantity, unit price, and
CBS code of an existing line item, subject to the same validity rules as
adding, including the lowest-level CBS code rule. Selecting a line item's
row SHALL open the detail panel beside the items tree in edit mode,
prefilled with the item's current values.

#### Scenario: Editing a line item
- **WHEN** the user selects a line-item row, changes its values to valid ones in the detail panel, and activates Save
- **THEN** the line item is updated and the project total reflects the new values

#### Scenario: Rejecting invalid edits
- **WHEN** the user activates Save with a quantity of zero or less or a CBS code outside the project's template or of a higher level
- **THEN** the line item is not changed and an error message is shown in the panel

## ADDED Requirements

### Requirement: Currency per line item
Every line item SHALL carry a currency chosen from the configured
currencies; the line-item panel's currency picker SHALL default to the
project's primary currency. A line item saved with a currency different
from the project's primary currency SHALL use that project's exchange-rate
table for conversion.

#### Scenario: Default currency
- **WHEN** the user adds a line item without changing the currency picker
- **THEN** the line item is stored with the project's primary currency and no exchange-rate row is needed

#### Scenario: Foreign currency
- **WHEN** the user picks EUR for a line item of a CHF project and saves
- **THEN** the line item is stored with currency EUR and the project's exchange-rate table gains an EUR row

### Requirement: Convert line-item totals into the project currency
The system SHALL convert every line item's total into the project's primary
currency using the project's exchange-rate table: positive totals (costs) with
the buy price, negative totals (credits) with the sell price, and totals in
the primary currency itself unchanged (rate 1). The converted value SHALL be
stored in an additional field (`total_default`) on the line item and SHALL be
recomputed whenever the item, its currency, the rates, or the project's
primary currency change.

#### Scenario: Cost in a foreign currency
- **WHEN** a line item totals 100 EUR and the EUR buy price is 1.10
- **THEN** its stored converted total is 110.00 in the project currency

#### Scenario: Credit in a foreign currency
- **WHEN** a line item totals -100 EUR and the EUR sell price is 1.05
- **THEN** its stored converted total is -105.00 in the project currency

### Requirement: Show both totals in the line-item tree
The line-item tree SHALL have the additional columns Currency, Total
(in the line item's own currency), and "Total in default currency"
(in the project's primary currency). Item rows SHALL show their currency
code, their total in the item's currency, and the converted total in the
project currency. Aggregation SHALL happen exclusively over the converted
totals in the project's primary currency.

#### Scenario: Entry rows aggregate in the project currency only
- **WHEN** a CBS entry row has line items in different currencies in its subtree
- **THEN** the entry row shows the sum of the converted totals in the project currency and leaves the item-currency Total column empty

#### Scenario: Mixed-currency project
- **WHEN** a CHF project has a 100 EUR line item (buy 1.10) and a 50 CHF line item
- **THEN** the item rows show 100.00 € / 110.00 CHF and 50.00 CHF / 50.00 CHF, and the project total is 160.00 CHF
