# Spec Delta

## MODIFIED Requirements

### Requirement: Round reported amounts to a configurable multiple
The system SHALL provide a "Round amounts" option in the cost summary (session state like the level switches). When active, each base fact — one detail cell of the fully expanded view — SHALL be rounded once to the nearest multiple of the rounding amount, with halves rounded away from zero, before any level aggregation; every aggregated cell (hidden levels, cost-type groups) SHALL sum the rounded base facts it combines. The rounding amount SHALL be configurable in the preferences (default 5000, one plain number independent of currency, values below 1 or malformed settings falling back to the default). Rounding SHALL be robust to binary float noise: a true half multiple arriving with conversion or product noise just below the boundary SHALL still round away from zero.

#### Scenario: Rounding to the default multiple
- **WHEN** the option is active with the default rounding amount 5000 and a cell holds 12300
- **THEN** the cell reports 10000, and a cell holding 2500 reports 5000 (half away from zero)

#### Scenario: Configured rounding amount
- **WHEN** the preferences set the rounding amount to 1000 and the option is active
- **THEN** every reported amount is a multiple of 1000

#### Scenario: Hidden levels sum the rounded base cells
- **WHEN** a level is hidden so two facts of 2600 each combine into one cell and the option is active with rounding amount 5000
- **THEN** the combined cell reports 10000 (5000 + 5000, the sum of the rounded base cells), not 5000

#### Scenario: Float noise at a half multiple
- **WHEN** a fact's true value is 7500 but float noise from currency conversion delivers 7499.9999999925 and the option is active with rounding amount 5000
- **THEN** the cell reports 10000 (half away from zero), not 5000

### Requirement: Keep totals consistent when rounding
When the rounding option is active, the system SHALL compute every total (phase totals, row totals, column totals, grand total) as the sum of the rounded base facts it covers, so each total is itself a multiple of the rounding amount, always equals the sum of the displayed rounded details, and is invariant when level switches (hide cost types, hide phases, collapsed phases) are toggled.

#### Scenario: Totals sum the rounded cells
- **WHEN** two detail cells of 2400 each round to 0 with rounding amount 5000
- **THEN** their total reports 0 (the sum of the rounded cells), not 5000

#### Scenario: Totals are invariant across display switches
- **WHEN** the rounding option is active and the user toggles the hide-cost-types or hide-phases switch or collapses a phase
- **THEN** every total that remains visible reports the same value as before the toggle

#### Scenario: Unrounded display is unaffected
- **WHEN** the rounding option is inactive
- **THEN** all amounts and totals are exact as before
