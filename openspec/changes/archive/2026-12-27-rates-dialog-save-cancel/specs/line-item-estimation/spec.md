# line-item-estimation Delta

## ADDED Requirements

### Requirement: Show computed totals in the line-item panel
The line-item detail panel SHALL show two additional read-only fields,
"Total in local currency" and "Total" (the amount converted into the
project's primary currency). The fields SHALL NOT be editable and SHALL be
recomputed whenever Qty, Unit price, or the picked currency changes, and
whenever the project's exchange-rate table changes while the panel is open.

#### Scenario: Totals follow Qty and Unit price edits
- **WHEN** the user edits Qty or Unit price in the line-item panel
- **THEN** "Total in local currency" and "Total" show the recomputed values immediately

#### Scenario: Totals follow the picked currency
- **WHEN** the user picks a different currency in the panel
- **THEN** "Total in local currency" is shown in that currency and "Total" uses its exchange rate

#### Scenario: Totals follow exchange-rate changes
- **WHEN** the user changes a buy price in the exchange-rates dialog while a line-item panel of the project is open
- **THEN** the panel's "Total" field shows the recomputed converted total

#### Scenario: Fields are read-only
- **WHEN** the user tries to edit the "Total in local currency" or "Total" field
- **THEN** the field does not accept input
