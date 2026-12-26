# Tasks

## 1. i18n core module

- [x] 1.1 Create `src/pinke/i18n.py` with module docstring, `CATALOGS` (English source keys, empty German catalog to start), module-level active language, `set_language()`, `current_language()`, `tr()` with fallback to the English source text, and `resolve_language(preference, system_locale)`; verify with a new `tests/test_i18n.py` covering lookup, fallback, and resolution (explicit choice, supported/unsupported system locale, default).
- [x] 1.2 Add a conftest fixture that pins the active language to English around each test (reset after), and verify the existing test suite still passes with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`.

## 2. German catalog and translatable strings

- [x] 2.1 Route every user-visible string in `src/pinke/app.py` (menus, actions, toolbar labels/tooltips, tab titles, table headers, labels, message boxes) through `tr()` and fill in the complete German catalog in `i18n.py`; verify by a test that switches to German and asserts key labels on the overview, project detail, CBS screens, and menus.
- [x] 2.2 Route all dialog texts in `src/pinke/dialogs.py` (titles, form labels, placeholders, error label texts) through `tr()` with German catalog entries; verify with dialog tests in both languages.
- [x] 2.3 Route validation and storage error messages in `src/pinke/validation.py` and `src/pinke/storage.py` through `tr()` with German catalog entries; verify existing validation/storage tests pass (pinned to English) and add German-message assertions.

## 3. Preferences dialog and menu entry

- [x] 3.1 Add a `PreferencesDialog` to `src/pinke/dialogs.py` with a language picker offering "System language" (default), English, and German, writing the choice to the QSettings key `i18n/language` on accept; verify with a dialog test (default choice, persistence of each option).
- [x] 3.2 Add the "Preferences…" action to the File menu in `MainWindow._build_menus` (between "New project" and "Quit"), opening the Preferences dialog; on accept, resolve and apply the new language immediately; verify with a `test_app.py` test that opens the dialog via the menu action and switches the language.
- [x] 3.3 Resolve the persisted preference on `MainWindow` construction (default "system") and apply it via `i18n.set_language()`; verify with a test that a saved "de" preference yields a German UI on construction and a saved "system" preference follows the (stubbed) system locale with English fallback.

## 4. Immediate retranslation

- [x] 4.1 Add `retranslate()` methods to `ProjectListScreen`, `ProjectDetailScreen`, `CbsManagerScreen`, `CbsEntriesScreen`, and `MainWindow` (menus, toolbar, tab texts, table headers), and a `MainWindow.apply_language()` that retranslates all open screens and tabs; verify with a test that switches the language while project and CBS tabs are open and asserts the visible texts changed without restart.

## 5. Bilingual BKP titles

- [x] 5.1 Add `src/pinke/bkp_seed_en.py` mapping every BKP seed entry code to an English title via a glossary of the unique German titles (official German wording in `bkp_seed.py` stays verbatim) and expose `localized_entry_title(template, entry)` / `localized_entry_label(template, entry)` helpers in `cbs.py`; verify the seed import, full code coverage, and helper behavior with unit tests (built-in vs user template, English vs German active language).
- [x] 5.2 Route all display sites of built-in entry titles (CBS entry table, parent combo, line-item dialog code combo) through `localized_entry_title()`; verify with a test that the built-in template's entries show German titles in German and English titles in English, while user template entries keep their original text.

## 6. Integration check

- [x] 6.1 Run the full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass; run `openspec validate add-internationalization --strict` and confirm it is valid.

## Workflow follow-up

- Commit the implementation in one git commit referencing the change name (e.g. `feat: add-internationalization ...`).
- Sync the delta specs into the main specs with `openspec-sync-specs` and archive the change with `openspec-archive-change`.
