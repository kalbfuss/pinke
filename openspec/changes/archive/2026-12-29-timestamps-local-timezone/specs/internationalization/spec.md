# internationalization Delta

## MODIFIED Requirements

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
