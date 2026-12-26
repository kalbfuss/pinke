# Proposal: status-bar-single-language-selection

## Why

The status bar language menu uses independently checkable actions. Qt
toggles an action's checkmark on click before any handler runs, and only
the application handler restores a consistent single-selection state.
Users can end up with several languages marked at once in the status bar
menu. A language choice is inherently single-choice: exactly one language
is active.

## What Changes

- The status bar language menu actions are grouped in an exclusive
  `QActionGroup`, giving them radio-button semantics: checking one action
  unchecks all others immediately at the widget level, and clicking the
  already-selected choice keeps it selected.
- The existing handler-side check-state sync in `retranslate()` remains as
  a consistency net (checked action = saved preference).
- No behavioral change to switching, persistence, or retranslation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `internationalization`: the status-bar requirement gains exclusive
  single-selection semantics for the language menu.

## Impact

- `src/pinke/app.py`: `MainWindow._build_status_bar` adds the actions to an
  exclusive `QActionGroup`.
- `tests/test_app.py`: tests assert that exactly one choice is marked after
  each pick (including real mouse clicks on the popup menu) and that
  clicking the selected choice keeps it selected.
