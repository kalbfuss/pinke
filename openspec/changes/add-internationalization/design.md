# Design

## Context

All user-visible strings are currently hard-coded English literals in
`src/pinke/app.py`, `src/pinke/dialogs.py`, `src/pinke/validation.py`, and
`src/pinke/storage.py`. The built-in BKP template's entry titles come from
`BKP_SEED_ENTRIES` in `src/pinke/bkp_seed.py` (official German wording), and
`Storage._sync_builtin_template()` refreshes those titles from the seed on
every startup — so the database always holds the German seed titles for
built-in entries. Per-user state (window geometry) already lives in an
injectable `QSettings`. See proposal.md for motivation.

## Goals / Non-Goals

**Goals:**
- One small, fully docstringed `pinke/i18n.py` module owning catalogs,
  language resolution, and the `tr()` lookup.
- Language change applies immediately to all open screens without restart.
- German catalog shipped complete; English is both the source language and
  the fallback.
- Built-in BKP titles displayed in the active language without a database
  schema change.

**Non-Goals:**
- No Qt Linguist/.ts/.qm toolchain and no build step (user decision:
  Python catalogs).
- No translation of user data (project names, line-item descriptions, user
  template names) and no right-to-left or locale-specific formatting
  (number/date formats stay as they are).
- No database schema change; the language preference lives in QSettings.

## Decisions

### 1. Python dictionary catalogs instead of Qt Linguist
`i18n.py` holds `CATALOGS: dict[str, dict[str, str]]` mapping language code
("en", "de") to a message catalog. The English source string is the message
key; `tr(text)` returns `CATALOGS[lang].get(text, text)`, so an untranslated
string automatically falls back to its English source. Rationale (user
decision): no compiled .qm files, no build step, catalogs are reviewable in
code reviews, and lookup is trivially unit-testable. Alternative considered:
`QTranslator` with .ts/.qm files — the Qt-standard path, but it adds a
compile step (lrelease) and splits translations out of the reviewable code
for an app this size.

### 2. Module-level active language with explicit setter
`i18n.py` keeps the active language as module state with
`set_language(code)`, `current_language()`, and `resolve_language(preference,
system_locale)`. `MainWindow` resolves the persisted preference on
construction and after every Preferences change and calls
`set_language()`. Views call `tr()` at construction time and inside a new
`retranslate()` method. Rationale: a module-level active language matches
the app's single-window structure and keeps `tr()` callable from anywhere
(validation, storage) without threading a translator object through every
layer. Alternative considered: passing a translator instance through all
constructors — explicit but invasive across MVC layers.

### 3. Preference storage and resolution
QSettings key `i18n/language` with values `"system"` (default), `"en"`,
`"de"`. Resolution order: explicit choice wins; `"system"` maps
`QLocale.system().name()` (e.g. "de_CH") to its language part ("de") and
uses it when a catalog exists; anything unsupported falls back to `"en"`.
The Preferences dialog offers "System language", "English", "German" and
writes the choice on accept.

### 4. Immediate retranslation via `retranslate()` methods
Every screen class (`ProjectListScreen`, `ProjectDetailScreen`,
`CbsManagerScreen`, `CbsEntriesScreen`) and `MainWindow` gains a
`retranslate()` method that re-sets every visible text (labels, table
headers, tab texts, menu/action texts, toolbar tooltips) from `tr()`.
`MainWindow.apply_language()` calls `retranslate()` on the overview, the
CBS overview, and all open project/template tabs, then rebuilds menus and
toolbar. Modal dialogs (`ProjectDialog`, `LineItemDialog`,
`PreferencesDialog`) are constructed fresh per use and pick up the active
language at construction, so they need no retranslate. Rationale: explicit
retranslate methods are easy to test offscreen and avoid a
QEvent-based dynamic retranslation mechanism. Alternative considered:
installing an event filter that reacts to `QEvent.LanguageChange` — more
Qt-idiomatic but harder to test and easier to miss spots.

### 5. Bilingual BKP titles without a schema change
The official German wording stays verbatim in `BKP_SEED_ENTRIES`
(`bkp_seed.py`); a new module `bkp_seed_en.py` maps every seed entry code
to an English title via a glossary of the unique German titles (repeated
titles translate consistently; import fails loudly on a missing entry).
Storage continues to sync the German title into the database (unchanged
behavior). `cbs.py` exposes `localized_entry_title(template, entry)` and
`localized_entry_label(template, entry)`: for built-in templates and a
non-German active language they return the English seed title, otherwise
the stored title; user data is never translated. All display sites that
show built-in entry titles (CBS entry table, parent combo, line-item
dialog code combo) route through these helpers. Rationale:
`_sync_builtin_template()` already overwrites built-in seed titles from
the seed on every startup, so user edits to those titles never persisted
anyway; keeping German in the DB and mapping at display time avoids a
migration. A separate translation module was chosen over extending the
seed tuples with a fourth element so the transcribed official data and
its tests stay untouched. Alternative considered: a `description_en`
column — robust but requires a schema migration for read-only reference
data.

### 6. Validation and error messages through `tr()` at raise time
`validation.py` and `storage.py` build their message texts with `tr()`, so
the error a user sees is in the active language. Tests pin the language
explicitly (fixture forcing "en") so existing message assertions stay
stable regardless of the host locale.

## Risks / Trade-offs

- [Risk] A missed hard-coded string stays untranslated → Mitigation: spec
  requirement "Translate all user-visible texts" plus a test that switches
  to German and asserts key labels on every screen; code review checklist.
- [Risk] Module-level language state leaks between tests → Mitigation:
  conftest fixture resets `i18n` to English around each test.
- [Trade-off] New languages are added by editing `i18n.py` (and the seed
  tuples for BKP titles) rather than dropping in a file — acceptable for a
  small app, and the catalog structure keeps the per-language diff small.
- [Risk] The system-locale mapping ("de_CH" → "de") is simplistic →
  Mitigation: resolution is a pure function with unit tests for
  supported/unsupported locales; falls back to English.

## Migration Plan

No data migration: the preference defaults to "system" when the QSettings
key is absent, and existing databases keep their German built-in titles.
Rollback is removing the change; no persisted state needs cleanup (an
orphaned `i18n/language` key is simply ignored by the old code).
