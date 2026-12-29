# Design

`format_timestamp(value)` in `pinke.i18n` currently does
`QDateTime.fromSecsSinceEpoch(...).toLocalTime()`, which depends on Qt's
system-timezone resolution. The change converts in Python instead:
`value.astimezone()` uses the C library's `localtime` (honors `TZ` at
runtime), the local wall-clock fields are put into a `QDateTime` only for
locale date-time formatting, and the moment's own abbreviation
(`local.tzname()`, DST-aware) is appended: "29.12.26 14:05 CET". Storage
stays UTC ISO-8601; only the display changes.
