# internationalization Delta

## MODIFIED Requirements

### Requirement: Format numbers for the active language
The system SHALL format monetary amounts with the configured number of
decimal places (default 0) and — unless the thousands separator is disabled —
with a group separator, using the decimal and group separators of the active
interface language (dot decimal and comma group for English, comma decimal
and dot group for German), and SHALL accept both decimal separators when
parsing numeric input.

#### Scenario: Amounts in English
- **WHEN** the active language is English, two decimal places are configured, and a total of 131.5 is displayed
- **THEN** the amount shows as "131.50"

#### Scenario: Amounts in German
- **WHEN** the active language is German, two decimal places are configured, and a total of 131.5 is displayed
- **THEN** the amount shows as "131,50"

#### Scenario: Default format has no decimals
- **WHEN** the active language is English and the default format (0 decimals, thousands separator on) is active and a total of 131.5 is displayed
- **THEN** the amount shows as "132"

#### Scenario: Group separator follows the language
- **WHEN** a total of 1234567.891 is displayed with the default format
- **THEN** the amount shows as "1,234,568" in English and as "1.234.568" in German

#### Scenario: Amounts with two configured decimals
- **WHEN** the decimal places are configured to 2 and a total of 131.5 is displayed
- **THEN** the amount shows as "131.50" in English and as "131,50" in German

#### Scenario: Thousands separator disabled
- **WHEN** the thousands separator is disabled and a total of 1234567.891 is displayed with 2 decimals
- **THEN** the amount shows as "1234567.89" in English and as "1234567,89" in German

#### Scenario: Prefilled amounts parse back
- **WHEN** a line-item dialog prefilled with a German-formatted price is confirmed unchanged
- **THEN** the parsed value equals the original price

## ADDED Requirements

### Requirement: Configure the cost number format in Preferences
The system SHALL offer a "Decimal places" setting (0-6, default 0) and a
"Thousands separator" checkbox (default checked) on the General tab of the
Preferences dialog. The separator characters SHALL follow the selected
interface language. Confirming SHALL persist both settings per user and
apply them immediately without a restart; they SHALL be restored on start.

#### Scenario: Defaults on first open
- **WHEN** the user opens the Preferences dialog before ever changing the number format
- **THEN** "Decimal places" shows 0 and "Thousands separator" is checked

#### Scenario: Override is applied immediately
- **WHEN** the user sets the decimal places to 2 in the Preferences dialog and confirms
- **THEN** all displayed amounts immediately show two decimals, without a restart

#### Scenario: Override survives a restart
- **WHEN** the user sets the decimal places to 2 and unchecks the thousands separator, quits, and relaunches the application
- **THEN** displayed amounts use two decimals and no group separator after the relaunch

#### Scenario: Separator characters follow the language
- **WHEN** the interface language is German and a total of 1234567.891 is displayed with the default format
- **THEN** the amount uses the German separators ("1.234.568"), regardless of the decimal-places setting
