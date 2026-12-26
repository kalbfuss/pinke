# Proposal: status-bar-language-switcher

## Why

Switching the interface language currently requires opening the Preferences
dialog through the File menu. Users who work in more than one language want
a quicker, always-visible way to see the active language and switch it.

## What Changes

- The main window gains a status bar at the bottom. Its right edge holds a
  language indicator button showing the active (resolved) language as an
  uppercase two-letter code (e.g. `EN`, `DE`).
- Clicking the indicator opens a menu with the same choices as the
  Preferences dialog: "System language", "English", "Deutsch". The saved
  preference is marked with a checkmark.
- Picking a choice applies the language immediately (same retranslation as
  the Preferences dialog) and saves the preference to QSettings at once.
- The indicator follows language changes made anywhere else (e.g. the
  Preferences dialog) and its menu labels are retranslated with the UI.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `internationalization`: new requirement for the status-bar language
  indicator with quick switching and immediate persistence.

## Impact

- `src/pinke/app.py`: `MainWindow` builds a status bar with a language
  button (QToolButton with an instant-popup QMenu) as a permanent right-edge
  widget; menu selection saves the preference, resolves the language, and
  retranslates; `retranslate()` updates the button code, tooltip, and menu
  labels/check state.
- `src/pinke/i18n.py`: unchanged (reuses `language_choices()`,
  `LANGUAGE_SETTING_KEY`, `current_language()`).
- `tests/test_app.py`: tests for the indicator code, quick switching with
  immediate persistence, system-locale resolution, and retranslation.
