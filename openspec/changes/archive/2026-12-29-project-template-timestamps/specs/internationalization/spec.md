# internationalization Delta

## ADDED Requirements

### Requirement: Format timestamps for the active language
The system SHALL format date-and-time values (Created, Last modified) with
the locale of the active interface language (short date-time format), showing
local time: German renders e.g. "29.12.26 14:05", English renders e.g.
"12/29/26, 2:05 PM". A missing timestamp SHALL render as an empty string (the
panels show a dash).

#### Scenario: Timestamp in German
- **WHEN** the active language is German and a timestamp of 2026-12-29 13:05 UTC is displayed in a CET (UTC+1) timezone
- **THEN** the field shows the German short date-time format of 14:05 local time, e.g. "29.12.26 14:05"

#### Scenario: Timestamp in English
- **WHEN** the active language is English and the same timestamp is displayed in a CET (UTC+1) timezone
- **THEN** the field shows the English short date-time format of 14:05 local time, e.g. "12/29/26, 2:05 PM"
