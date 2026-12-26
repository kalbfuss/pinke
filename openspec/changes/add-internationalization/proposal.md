# Proposal: add-internationalization

## Why

The application is currently English-only, while its domain (Swiss/German
construction cost estimation, SIA BKP) and its user base are German-speaking.
Users want to work in their own language, with the system language as the
sensible default and German available from the start.

## What Changes

- New `pinke/i18n.py` module with Python message catalogs: English source
  strings as keys, a German catalog shipped from the start, English as the
  fallback for any missing translation. New translations are added by
  extending the catalogs.
- A new "Preferences…" menu entry opens a Preferences dialog where the user
  picks the interface language. Options: "System language" (default), plus
  each available language (English, German).
- Language resolution: the saved preference wins; "System language" resolves
  via the Qt system locale; any unsupported or missing language falls back to
  English.
- The chosen language takes effect immediately: all visible texts (menus,
  toolbar tooltips, tab titles, tables, dialogs, validation and error
  messages) are retranslated without restarting the application.
- The built-in BKP template titles (`bkp_seed.py`) become bilingual: the
  official German wording is kept and an English translation is added; the
  entry list shows the titles in the active language. User-created template
  and project data are not translated.
- The language preference is persisted in the per-user QSettings (alongside
  the window geometry), not in the SQLite database.

## Capabilities

### New Capabilities

- `internationalization`: language preference and its persistence, language
  resolution (system default, English fallback), message catalogs with
  German shipped, immediate retranslation of the UI, and bilingual built-in
  BKP titles.

### Modified Capabilities

- `app-shell`: the "English user interface" requirement is replaced by a
  localized-UI requirement, and the menu bar requirement gains the
  Preferences entry.

## Impact

- `src/pinke/i18n.py` (new): catalogs, language resolution, `tr()` lookup.
- `src/pinke/app.py`: all user-visible strings routed through `tr()`;
  Preferences menu entry and dialog; retranslation on language change.
- `src/pinke/dialogs.py`: dialog texts routed through `tr()`.
- `src/pinke/validation.py`, `src/pinke/storage.py`: error message texts
  routed through `tr()` (shared rules stay in `validation.py`).
- `src/pinke/bkp_seed_en.py` (new): English titles for the built-in BKP
  seed entries (official German wording in `bkp_seed.py` stays verbatim).
- `tests/`: new `test_i18n.py`; existing UI tests extended for language
  switching and fallback.
- No database schema changes; the preference lives in QSettings.
