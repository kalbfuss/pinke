# Spec Delta

## ADDED Requirements

### Requirement: Round reported amounts to a configurable multiple
The system SHALL provide a "Round amounts" option in the cost summary (session state like the level switches). When active, every reported amount SHALL be rounded to the nearest multiple of the rounding amount, with halves rounded away from zero. The rounding amount SHALL be configurable in the preferences (default 5000, one plain number independent of currency, values below 1 or malformed settings falling back to the default). Level aggregation SHALL happen before rounding.

#### Scenario: Rounding to the default multiple
- **WHEN** the option is active with the default rounding amount 5000 and a cell holds 12300
- **THEN** the cell reports 10000, and a cell holding 2500 reports 5000 (half away from zero)

#### Scenario: Configured rounding amount
- **WHEN** the preferences set the rounding amount to 1000 and the option is active
- **THEN** every reported amount is a multiple of 1000

#### Scenario: Aggregation before rounding
- **WHEN** a level is hidden so two facts of 2600 each combine into one cell and the option is active with rounding amount 5000
- **THEN** the combined cell reports 5000 (5200 rounded once), not 10000

### Requirement: Keep totals consistent when rounding
When the rounding option is active, the system SHALL compute every total (phase totals, row totals, column totals, grand total) as the sum of the rounded cells it covers, so each total is itself a multiple of the rounding amount and always equals the sum of the displayed rounded details.

#### Scenario: Totals sum the rounded cells
- **WHEN** two detail cells of 2400 each round to 0 with rounding amount 5000
- **THEN** their total reports 0 (the sum of the rounded cells), not 5000

#### Scenario: Unrounded display is unaffected
- **WHEN** the rounding option is inactive
- **THEN** all amounts and totals are exact as before
