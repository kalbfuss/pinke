# Proposal: Show timestamps in the local timezone, with the zone visible

## Problem

Created/Last modified are stored as UTC and rendered as a bare local
time. The displayed value does not show *which* timezone it is in, and the
conversion relies on Qt's system-timezone cache, which can disagree with the
OS timezone (e.g. in containers).

## Change

`format_timestamp()` converts the stored UTC timestamp to local time via the C
library (`datetime.astimezone()`, which honors the OS `TZ`) and appends the
local timezone abbreviation of that moment, so the detail panels show e.g.
"29.12.26 14:05 CET" (German) or "12/29/26 2:05 PM CET" (English) — local time,
with the local zone explicit.

## Scope

- In scope: `i18n.format_timestamp`, its tests, the internationalization
  spec scenario.
- Out of scope: storage format (still UTC), editing timestamps.
