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
projects still use.

#### Scenario: Viewing the seeded currencies
- **WHEN** the user opens the Currencies tab of the Preferences dialog on a fresh database
- **THEN** CHF (no symbol, after the amount), EUR (€ after the amount), and USD ($ before the amount) are listed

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
amount as configured for that currency, or the 3-letter code after the
amount when the currency has no symbol.

#### Scenario: Currency with a symbol after the amount
- **WHEN** a project uses EUR (€ after the amount) and a cost figure is displayed
- **THEN** the figure reads "<amount> €"

#### Scenario: Currency with a symbol before the amount
- **WHEN** a project uses USD ($ before the amount) and a cost figure is displayed
- **THEN** the figure reads "$<amount>"

#### Scenario: Currency without a symbol
- **WHEN** a project uses CHF (no symbol) and a cost figure is displayed
- **THEN** the figure reads "<amount> CHF"
