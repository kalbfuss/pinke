# internationalization Specification

## Purpose

Lets users work in their own language: a persisted language preference
(system language by default, English as fallback), complete German and
English message catalogs, immediate retranslation of the whole UI on
language change, and bilingual titles for the built-in BKP template.

## Requirements

### Requirement: Choose the interface language in a Preferences dialog
The system SHALL offer a "Preferences…" menu entry that opens a modal
Preferences dialog in which the user picks the interface language. The
offered choices SHALL be "System language" (the default), English, and
German.

#### Scenario: Opening the Preferences dialog
- **WHEN** the user picks "Preferences…" from the menu bar
- **THEN** a modal dialog is shown with a language picker offering System language, English, and German

#### Scenario: Default choice is the system language
- **WHEN** the user opens the Preferences dialog before ever choosing a language
- **THEN** the language picker shows "System language" as the current choice

### Requirement: Persist the language preference across restarts
The system SHALL save the chosen language preference when the user confirms
the Preferences dialog and SHALL restore it on the next application start.
The preference SHALL be stored per user outside the project database.

#### Scenario: Preference survives a restart
- **WHEN** the user selects German in the Preferences dialog, quits, and relaunches the application
- **THEN** the user interface is shown in German after the relaunch

#### Scenario: System language choice survives a restart
- **WHEN** the user selects "System language", quits, and relaunches the application
- **THEN** the language is resolved from the system locale again after the relaunch

### Requirement: Resolve the effective language with English fallback
The system SHALL resolve the effective interface language as follows: an
explicitly chosen language wins; "System language" resolves from the
operating system's locale; an unsupported system locale or a language
without a catalog SHALL fall back to English.

#### Scenario: Explicit choice wins over the system locale
- **WHEN** the user explicitly chose German and the system locale is English
- **THEN** the user interface is shown in German

#### Scenario: System locale without a catalog falls back to English
- **WHEN** the preference is "System language" and the system locale is French (no French catalog exists)
- **THEN** the user interface is shown in English

#### Scenario: Supported system locale is used
- **WHEN** the preference is "System language" and the system locale is German
- **THEN** the user interface is shown in German

### Requirement: Translate all user-visible texts
The system SHALL route every user-visible text — menu and action labels,
toolbar tooltips, tab titles, table headers, dialog texts, and validation
and error messages — through the translation lookup, so that no screen
shows a hard-coded untranslated string. Translations SHALL be maintained
in gettext .po files per language (domain `pinke`, msgid = English source
text) and compiled to .mo files with pybabel.

#### Scenario: Switching to German translates the whole UI
- **WHEN** the active language is German
- **THEN** menus, toolbar tooltips, tab titles, table headers, dialogs, and error messages appear in German

#### Scenario: Missing translation falls back to the English source text
- **WHEN** a text has no entry in the active language's catalog
- **THEN** the English source text is shown for that text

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

### Requirement: Show built-in BKP titles in the active language
The system SHALL keep the official German wording of the built-in BKP
template's entry titles and SHALL also provide an English translation of
each title; the entry lists and pickers SHALL display the titles in the
active language. The translations SHALL be maintained in the gettext
domain `pinke-bkp` with the official German titles as msgids. User-created
templates, projects, and line items SHALL NOT be translated.

#### Scenario: Browsing the built-in template in German
- **WHEN** the active language is German and the user opens the built-in BKP template
- **THEN** the entry titles appear in their official German wording

#### Scenario: Browsing the built-in template in English
- **WHEN** the active language is English and the user opens the built-in BKP template
- **THEN** the entry titles appear in their English translation

#### Scenario: User data stays untranslated
- **WHEN** the active language changes
- **THEN** project names, line-item descriptions, and user template names keep their original text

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

### Requirement: Format timestamps for the active language
The system SHALL format date-and-time values (Created, Last modified) in the
local timezone — converted with the operating system's timezone rules — and
SHALL show the local timezone abbreviation together with the time, using the
locale of the active interface language for the date-time part: German
renders e.g. "29.12.26 14:05 CET", English renders e.g. "12/29/26 2:05 PM
CET". A missing timestamp SHALL render as an empty string (the panels show a
dash). Stored timestamps remain UTC.

#### Scenario: Timestamp in German
- **WHEN** the active language is German, the system timezone is Europe/Zurich (CET, UTC+1 in December), and a timestamp of 2026-12-29 13:05 UTC is displayed
- **THEN** the field shows "29.12.26 14:05 CET"

#### Scenario: Timestamp in English
- **WHEN** the active language is English, the system timezone is Europe/Zurich (CET, UTC+1 in December), and the same timestamp is displayed
- **THEN** the field shows "12/29/26 2:05 PM CET"

#### Scenario: Timestamp on a UTC system
- **WHEN** the system timezone is UTC and a timestamp of 2026-12-29 13:05 UTC is displayed
- **THEN** the field shows the UTC time with the UTC zone, e.g. "29.12.26 13:05 UTC" in German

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
