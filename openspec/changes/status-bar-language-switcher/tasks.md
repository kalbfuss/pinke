# Tasks

## 1. Status bar language indicator

- [x] 1.1 Add a status bar to `MainWindow` with a language indicator button (QToolButton with instant-popup QMenu) as a permanent right-edge widget, showing the resolved active language as an uppercase two-letter code; build one checkable menu action per `language_choices()` entry, stored by preference value; verify with a `test_app.py` test that the indicator shows "EN" with English active and "DE" with a saved "de" preference.
- [x] 1.2 Wire menu selection to save the preference to QSettings (with sync), resolve the language, and apply it immediately via the existing `_resolve_language()` + `apply_language()` path; verify with a test that picking "de" in the indicator menu switches the UI to German at once and persists the preference across a relaunch.
- [x] 1.3 Extend `MainWindow.retranslate()` to update the indicator (button code, translated tooltip, menu action texts, and check state) in place; verify with a test that the menu labels follow the active language (e.g. "Systemsprache" in German) and that the indicator follows a language change made via the Preferences dialog.

## 2. Integration check

- [x] 2.1 Run the full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass; run `openspec validate status-bar-language-switcher --strict` and confirm it is valid.

## Workflow follow-up

- Commit the implementation in one git commit referencing the change name (e.g. `feat: status-bar-language-switcher ...`).
- Sync the delta spec into the main `internationalization` spec with `openspec-sync-specs` and archive the change with `openspec-archive-change`.
