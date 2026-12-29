# currencies Delta

## MODIFIED Requirements

### Requirement: Configure currencies
The system SHALL let users configure the available currencies in the
Preferences dialog: each currency has a 3-letter uppercase code, an optional
currency symbol, and whether the symbol is placed before or after the amount.
The system SHALL seed CHF, EUR, and USD on first start and SHALL reject
duplicate codes, malformed codes, and the deletion of a currency that
projects still use. On startup the system SHALL upgrade the CHF row of an
existing database still in the old seed state (empty symbol, suffix position)
to "SFr." placed before the amount (a custom user-set symbol or position
SHALL be left untouched).

#### Scenario: Viewing the seeded currencies
- **WHEN** the user opens the Currencies tab of the Preferences dialog on a fresh database
- **THEN** CHF (SFr. before the amount), EUR (€ after the amount), and USD ($ before the amount) are listed

#### Scenario: Upgrading an existing database
- **WHEN** the application starts with a database whose CHF row still has the old empty symbol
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

#### Scenario: CHF uses the SFr. symbol before the amount
- **WHEN** a project uses CHF (SFr. before the amount) and a cost figure is displayed
- **THEN** the figure reads "SFr. <amount>"

#### Scenario: Currency with a symbol before the amount
- **WHEN** a project uses USD ($ before the amount) and a cost figure is displayed
- **THEN** the figure reads "$ <amount>"

#### Scenario: Currency without a symbol
- **WHEN** a project uses a user-added currency without a symbol and a cost figure is displayed
- **THEN** the figure reads "<amount> <3-letter code>"
