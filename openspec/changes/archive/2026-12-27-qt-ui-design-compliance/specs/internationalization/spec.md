# Spec Delta

## ADDED Requirements

### Requirement: Format numbers for the active language
The system SHALL format monetary amounts with two decimals using the decimal
separator of the active interface language (dot for English, comma for
German), without group separators, and SHALL accept both separators when
parsing numeric input.

#### Scenario: Amounts in English
- **WHEN** the active language is English and a total of 131.5 is displayed
- **THEN** the amount shows as "131.50"

#### Scenario: Amounts in German
- **WHEN** the active language is German and a total of 131.5 is displayed
- **THEN** the amount shows as "131,50"

#### Scenario: Prefilled amounts parse back
- **WHEN** a line-item dialog prefilled with a German-formatted price is confirmed unchanged
- **THEN** the parsed value equals the original price
