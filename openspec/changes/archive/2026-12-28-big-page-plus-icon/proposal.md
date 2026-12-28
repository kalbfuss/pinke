# Proposal

## Why

The Add project and Add item toolbar actions use a small sheet-with-plus
icon (the page occupies only about half of the icon canvas, shrunk to make
room for the plus badge). The user wants a big page with the plus badge
instead.

## What Changes

- `ui_helpers.make_page_with_plus_icon`: the page now fills the icon canvas
  minus the margin (a large sheet), with the plus badge overlapping its
  bottom-right corner. Both creation actions (Add project, Add item) use
  this function, so one change covers both.
- Spec: app-shell's toolbar requirement says "large white page with a plus
  badge" for the Add project / Add item icons.
- Tests: a small pixmap-geometry test pins the big page (page spans most of
  the icon) and the plus badge; then the full suite.

## Capabilities

### Modified Capabilities
- `app-shell`: the Add project / Add item toolbar icons are a large white
  page with a plus badge.

## Impact

- `src/pinke/ui_helpers.py` (`make_page_with_plus_icon`)
- `openspec/specs/app-shell/spec.md`
- `tests/` (icon geometry test)
