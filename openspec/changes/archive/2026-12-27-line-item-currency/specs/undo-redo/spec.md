# undo-redo Delta

## ADDED Requirements

### Requirement: Undo exchange-rate edits and rate conversions
The system SHALL record `set_exchange_rate` calls and the exchange-rate
changes caused by changing a project's primary currency (`update_project`)
in the undo history, so undoing restores the previous rates and all line
items' previous converted totals.

#### Scenario: Undoing a rate change
- **WHEN** the user changes a buy price in the exchange-rates tab and then undoes
- **THEN** the old buy price and the previously computed converted totals are restored

#### Scenario: Undoing a primary-currency change
- **WHEN** the user changes the project's primary currency (converting the rate table) and then undoes
- **THEN** the old primary currency, the old rate table, and the old converted totals are restored
