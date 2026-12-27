# currencies Delta

## REMOVED Requirements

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

## ADDED Requirements

### Requirement: Exchange rates dialog
The system SHALL offer an "Exchange rates" toolbar action on the project
detail tab that opens a modal dialog showing the project's exchange-rate
table: exactly the currencies used by the project's line items (other than
the primary currency) with editable Buy price and Sell price columns, headed by
an explanation that the prices refer to 1 unit of the listed currency in the
project's primary currency. The dialog SHALL NOT open a tab.

#### Scenario: Opening the dialog
- **WHEN** the user activates Exchange rates on a project detail tab whose line items use EUR and USD besides the primary currency CHF
- **THEN** a modal dialog shows the rows EUR and USD with their buy and sell prices, and no new tab is opened

#### Scenario: Editing a price
- **WHEN** the user changes the buy price of EUR in the exchange-rates dialog
- **THEN** the new price is stored immediately, the dialog stays open, and the project detail's converted totals reflect it
