# internationalization Delta

## MODIFIED Requirements

### Requirement: Apply a language change immediately
The system SHALL retranslate all visible texts of the running application
when the user confirms a different language in the Preferences dialog,
without requiring a restart. This includes locale-formatted values such as
the Created/Last modified timestamps in open detail panels, which SHALL be
re-rendered in the new language's date-time format.

#### Scenario: Switching language while the app is running
- **WHEN** the user changes the language from English to German in the Preferences dialog and confirms
- **THEN** all visible texts of every open screen switch to German immediately

#### Scenario: Open dialogs and tabs follow the new language
- **WHEN** the language changes while project or CBS tabs are open
- **THEN** the open tabs and their tables show their texts in the new language

#### Scenario: Open detail panels reformat their timestamps
- **WHEN** the language changes while a project or CBS template detail panel is open and showing Created/Last modified
- **THEN** the timestamp values are re-rendered immediately in the new language's locale date-time format (e.g. "12/29/26 1:05 PM" becomes "29.12.26 14:05")
