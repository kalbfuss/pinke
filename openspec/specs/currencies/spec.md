# currencies Specification

## Purpose

TBD - created by archiving change project-currencies. Update Purpose after archive.

## Requirements

### Requirement: Configure currencies
The system SHALL let users configure the available currencies in the
Preferences dialog: each currency has a 3-letter uppercase code, an optional
currency symbol, and whether the symbol is placed before or after the amount.
The system SHALL seed CHF, EUR, and USD on first start and SHALL reject
duplicate codes, malformed codes, and the deletion of a currency that
projects still use. On startup the system SHALL upgrade the CHF row of an
existing database still in the old seed state (empty symbol, suffix position)
to "SFr." placed before the amount (a custom user-set symbol or position SHALL be
left untouched).

#### Scenario: Viewing the seeded currencies
- **WHEN** the user opens the Currencies tab of the Preferences dialog on a fresh database
- **THEN** CHF (SFr. before the amount), EUR (€ after the amount), and USD ($ before the amount) are listed

#### Scenario: Upgrading an existing database
- **WHEN** the application starts with a database whose CHF row still has the old empty symbol and suffix position
- **THEN** the CHF symbol becomes "SFr." before the amount; a CHF row with a custom non-empty symbol or a custom position is unchanged

#### Scenario: Adding a currency
- **WHEN** the user adds a currency with a valid 3-letter code, an optional symbol, and a symbol position
- **THEN** the currency is stored and appears in the currency list

#### Scenario: Rejecting an invalid or duplicate code
- **WHEN** the user saves a currency whose code is not exactly 3 uppercase letters or already exists
- **THEN** no currency is stored and an error message is shown

#### Scenario: Deleting a currency in use
- **WHEN** the user deletes a currency that at least one project uses as its primary currency
- **THEN** the deletion is rejected with an error message and the currency remains

### Requirement: Store a primary currency per project
The system SHALL store a primary currency for every project, defaulting to
CHF (backfilled for projects of existing databases), and SHALL let users
change it in the project detail panel via a currency picker listing the
configured currencies.

#### Scenario: Creating a project
- **WHEN** the user creates a project without picking a currency
- **THEN** the project is stored with CHF as its primary currency

#### Scenario: Changing the primary currency
- **WHEN** the user picks a different currency in the project detail panel and saves
- **THEN** the project is stored with the picked currency

### Requirement: Format cost figures with the project's currency
The system SHALL render every displayed cost figure — the overview Total
column, line-item unit prices and totals, and the project total — with the
project's primary currency: the currency symbol placed before or after the
amount as configured for that currency and separated from the amount by a
space, or the 3-letter code after the amount when the currency has no
symbol.

#### Scenario: Currency with a symbol after the amount
- **WHEN** a project uses EUR (€ after the amount) and a cost figure is displayed
- **THEN** the figure reads "<amount> €"

#### Scenario: Currency with a symbol before the amount
- **WHEN** a project uses USD ($ before the amount) and a cost figure is displayed
- **THEN** the figure reads "$ <amount>"

#### Scenario: CHF uses the SFr. symbol before the amount
- **WHEN** a project uses CHF (SFr. before the amount) and a cost figure is displayed
- **THEN** the figure reads "SFr. <amount>"

#### Scenario: Currency without a symbol
- **WHEN** a project uses a user-added currency without a symbol and a cost figure is displayed
- **THEN** the figure reads "<amount> <3-letter code>"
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
- **WHEN** the user edits the buy or sell price of a used currency in the exchange-rates dialog and the values are positive
- **THEN** the new prices are stored and every line item's converted total is recomputed

#### Scenario: Rejecting non-positive rates
- **WHEN** the user enters a buy or sell price of zero or less
- **THEN** the change is rejected with an error message and the stored prices stay unchanged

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

### Requirement: Exchange rates dialog
The system SHALL offer an "Exchange rates" toolbar action on the project
detail tab that opens a modal dialog showing the project's exchange-rate
table: exactly the currencies used by the project's line items (other than
the primary currency) with editable Buy price and Sell price columns, headed by
an explanation that the prices refer to 1 unit of the listed currency in the
project's primary currency. The dialog SHALL NOT open a tab.

#### Scenario: Dialog buttons and size
- **WHEN** the exchange-rates dialog is opened
- **THEN** it has Save and Cancel buttons and is sized so the whole table is visible without scrolling

#### Scenario: Opening the dialog
- **WHEN** the user activates Exchange rates on a project detail tab whose line items use EUR and USD besides the primary currency CHF
- **THEN** a modal dialog shows the rows EUR and USD with their buy and sell prices, and no new tab is opened

#### Scenario: Editing a price
- **WHEN** the user changes the buy price of EUR in the exchange-rates dialog and activates Save
- **THEN** the new price is stored and the project detail's converted totals reflect it

#### Scenario: Cancelling discards all changes
- **WHEN** the user edits several prices in the exchange-rates dialog and activates Cancel
- **THEN** the dialog closes and no price is stored; the exchange-rate table is unchanged

#### Scenario: Saving rejects invalid input
- **WHEN** the user enters a buy or sell price of zero or less and activates Save
- **THEN** the dialog stays open, shows an error message, and nothing is stored

#### Scenario: Dialog fits its table
- **WHEN** the exchange-rates dialog is opened
- **THEN** the dialog is wide enough that the whole rate table is visible without a horizontal scrollbar
