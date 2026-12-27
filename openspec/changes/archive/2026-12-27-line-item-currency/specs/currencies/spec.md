# currencies Delta

## ADDED Requirements

### Requirement: Exchange-rate table per project
The system SHALL store one exchange-rate table per project in the
`exchange_rates` table: one row per currency used by the project's line
items other than the project's primary currency, with a buy price and a
sell price of 1 unit of that currency in the primary currency. The table
SHALL never contain the project's primary currency itself.

#### Scenario: First line item in a foreign currency
- **WHEN** the user saves a line item whose currency differs from the project's primary currency
- **THEN** an exchange-rate row for that currency is created with buy = sell = 1.0 and the line item's converted total equals its raw total

#### Scenario: Rate row follows usage
- **WHEN** the last line item of a foreign currency is deleted or changed back to the primary currency
- **THEN** the exchange-rate row of that currency is removed

#### Scenario: Rate row created and removed with usage
- **WHEN** a line item is saved with a currency different from the project's primary currency
- **THEN** an exchange-rate row for that currency is created with buy = sell = 1.0
- **WHEN** no line item uses that currency anymore
- **THEN** the exchange-rate row is removed

#### Scenario: Rate row is editable
- **WHEN** the user edits the buy or sell price of a used currency in the exchange-rates tab and the values are positive
- **THEN** the new prices are stored and every line item's converted total is recomputed

#### Scenario: Rejecting non-positive rates
- **WHEN** the user enters a buy or sell price of zero or less
- **THEN** the change is rejected with an error message and the stored prices stay unchanged

### Requirement: Exchange rates tab
The system SHALL offer an "Exchange rates" toolbar action on the project
detail tab that opens the project's exchange-rate table in its own closable
tab. The tab SHALL list exactly the currencies used by the project's line
items (other than the primary currency) with editable Buy price and Sell
price columns, headed by an explanation that the prices refer to 1 unit of
the listed currency in the project's primary currency.

#### Scenario: Opening the tab
- **WHEN** the user activates Exchange rates on a project detail tab whose line items use EUR and USD besides the primary currency CHF
- **THEN** a new tab shows the rows EUR and USD with their buy and sell prices

#### Scenario: Editing a price
- **WHEN** the user changes the buy price of EUR in the exchange-rates tab
- **THEN** the new price is stored immediately and the project detail's converted totals reflect it

### Requirement: Convert rates when the primary currency changes
The system SHALL convert the project's exchange-rate table automatically when
the project's primary currency changes, dividing every stored rate by the old
rate of the new primary currency (1.0 when it was the old primary or has no
stored rate), and SHALL recompute all line items' converted totals against
the new primary currency.

#### Scenario: Changing CHF to EUR
- **WHEN** a project with primary currency CHF and a stored EUR rate of 1.10 (buy and sell) switches its primary currency to EUR
- **THEN** every stored rate is divided by 1.10, the EUR row is removed, a CHF row with 1/1.10 is added if line items use CHF, and all converted totals are expressed in EUR

### Requirement: Protect currencies used by line items
The system SHALL reject deleting a configured currency that is used as the
primary currency of any project, as the currency of any line item, or in any
project's exchange-rate table.

#### Scenario: Deleting a currency used by a line item
- **WHEN** the user deletes a currency that a line item uses (but no project uses as primary currency)
- **THEN** the deletion is rejected with an error message
