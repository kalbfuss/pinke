# currencies Delta

## MODIFIED Requirements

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
