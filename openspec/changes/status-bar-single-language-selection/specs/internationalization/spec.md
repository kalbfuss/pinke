# Spec Delta

## MODIFIED Requirements

### Requirement: Show the active language in the status bar and switch quickly
The system SHALL show a status bar at the bottom of the main window whose
right edge holds a language indicator displaying the active (resolved)
language as an uppercase two-letter code (e.g. EN, DE). Clicking the
indicator SHALL open a menu offering the same choices as the Preferences
dialog ("System language", "English", "Deutsch"); picking a choice SHALL
apply the language immediately and save the preference at once. At most one
choice SHALL be marked as selected at any time.

#### Scenario: Indicator shows the active language code
- **WHEN** the active language is German
- **THEN** the status bar indicator at the bottom right shows "DE"

#### Scenario: Quick switch applies and persists immediately
- **WHEN** the user picks English in the indicator menu
- **THEN** the whole UI switches to English immediately, the preference is saved, and a relaunch still starts in English

#### Scenario: System choice resolves via the system locale
- **WHEN** the user picks "System language" in the indicator menu
- **THEN** the preference "system" is saved and the language resolves from the system locale with English fallback

#### Scenario: Indicator follows changes from the Preferences dialog
- **WHEN** the language is changed via the Preferences dialog
- **THEN** the status bar indicator shows the new language code

#### Scenario: Menu labels follow the active language
- **WHEN** the active language is German
- **THEN** the indicator menu shows its labels in German (e.g. "Systemsprache")

#### Scenario: Selecting a choice unmarks the previous one
- **WHEN** the user picks a different language in the indicator menu
- **THEN** exactly that choice is marked as selected and the previously selected choice is unmarked

#### Scenario: Clicking the selected choice keeps it selected
- **WHEN** the user clicks the already-selected choice in the indicator menu
- **THEN** that choice remains the only one marked as selected
