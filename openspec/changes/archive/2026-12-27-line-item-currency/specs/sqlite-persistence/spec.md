# sqlite-persistence Delta

## ADDED Requirements

### Requirement: Persist line-item currencies and converted totals
The system SHALL store each line item's currency in a nullable
`line_items.currency_code` column and its converted total in the project's
primary currency in a nullable `line_items.total_default` column, adding
both columns to existing databases and backfilling them (currency = the
project's primary currency, converted total = quantity × unit price).

#### Scenario: Old database is migrated
- **WHEN** an existing database without the new columns is opened
- **THEN** the columns are added and every existing line item gets the project's primary currency and total_default = quantity × unit price

### Requirement: Persist the per-project exchange-rate table
The system SHALL store the exchange-rate table in an `exchange_rates` table
(id, project_id, currency_code, buy_price, sell_price; unique per
project+currency) in the SQLite database, SHALL reload it on startup, and
SHALL include it in undo/redo snapshots.

#### Scenario: Rates survive a restart
- **WHEN** the user edits a buy price, quits, and relaunches the application
- **THEN** the exchange-rates tab shows the edited price after relaunch
