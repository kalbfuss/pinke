# internationalization Delta

## MODIFIED Requirements

### Requirement: Configure the cost number format in Preferences
The system SHALL offer a "Decimal places" setting (0-6, default 0), a
"Thousands separator" checkbox (default checked), and a "Custom separators"
checkbox (default unchecked) with two single-character separator fields on
the General tab of the Preferences dialog. The separator characters SHALL
follow the selected interface language unless overridden. Confirming SHALL
persist the settings per user and apply them immediately without a restart;
they SHALL be restored on start.

#### Scenario: Defaults on first open
- **WHEN** the user opens the Preferences dialog before ever changing the number format
- **THEN** "Decimal places" shows 0, "Thousands separator" is checked, and "Custom separators" is unchecked with the separator fields disabled

#### Scenario: Override is applied immediately
- **WHEN** the user sets the decimal places to 2 in the Preferences dialog and confirms
- **THEN** all displayed amounts immediately show two decimals, without a restart

#### Scenario: Override survives a restart
- **WHEN** the user sets the decimal places to 2 and unchecks the thousands separator, quits, and relaunches the application
- **THEN** displayed amounts use two decimals and no group separator after the relaunch

#### Scenario: Separator characters follow the language
- **WHEN** the interface language is German and "Custom separators" is unchecked and a total of 1234567.891 is displayed with the default format
- **THEN** the amount uses the German separators ("1.234.568")

#### Scenario: Custom separators are validated
- **WHEN** the user checks "Custom separators" and enters the same character in both separator fields and confirms
- **THEN** the dialog stays open with an error message and nothing is persisted

## ADDED Requirements

### Requirement: Override the separator characters in Preferences
When "Custom separators" is checked in the Preferences dialog, the system
SHALL use the entered decimal and group separator characters for all
displayed amounts instead of the locale's, SHALL require each to be exactly
one character and the two to differ, and SHALL persist the choice per user
across restarts. When "Custom separators" is unchecked, the stored custom
characters SHALL be cleared and the separators SHALL follow the interface
language again.

#### Scenario: Custom separators replace the locale's
- **WHEN** the interface language is German, "Custom separators" is checked, the decimal separator is set to "." and the group separator to "," and a total of 1234567.891 is displayed with 2 decimals
- **THEN** the amount shows as "1,234,567.89"

#### Scenario: Custom separators apply immediately
- **WHEN** the user enables "Custom separators" in the Preferences dialog, sets the group separator to a space, and confirms
- **THEN** all displayed amounts immediately use the space as group separator, without a restart

#### Scenario: Unchecking clears the override
- **WHEN** the user unchecks "Custom separators", quits, and relaunches the application
- **THEN** displayed amounts use the locale separators of the active language again

#### Scenario: Custom separators survive a restart
- **WHEN** the user sets custom separators, quits, and relaunches the application
- **THEN** displayed amounts still use the custom characters after the relaunch
