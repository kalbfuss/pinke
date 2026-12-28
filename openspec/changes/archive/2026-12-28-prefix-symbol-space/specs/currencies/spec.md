# currencies Delta

## MODIFIED Requirements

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

#### Scenario: Currency without a symbol
- **WHEN** a project uses CHF (no symbol) and a cost figure is displayed
- **THEN** the figure reads "<amount> CHF"
