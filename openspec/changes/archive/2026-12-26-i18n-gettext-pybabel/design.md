# Design

## Context

`pinke/i18n.py` currently holds Python dict catalogs (`CATALOGS`) keyed by
English source strings; `pinke/bkp_seed_en.py` holds a glossary mapping the
official German BKP titles to English ones, looked up by entry code in
`cbs.localized_entry_title`. Language resolution, preference storage
(QSettings key `i18n/language`), and the status-bar/preferences switchers
are independent of the catalog backend. Verified against the installed
toolchain (Babel 2.19, Python 3.13):

- `pybabel extract` only finds literal string arguments of configured
  keywords; msgids looked up through variables (validation field names,
  the `TOP_LEVEL_LABEL` constant) are missed unless declared in a no-op
  call.
- `gettext.translation(domain, localedir, languages=[...], fallback=True)`
  returns a `NullTranslations` (msgid passthrough) when no catalog exists —
  this gives the English fallback for free.
- `pybabel update` marks msgids missing from a fresh .pot as obsolete and
  `msgfmt` excludes obsolete entries from .mo — so extraction completeness
  is load-bearing.

## Goals / Non-Goals

**Goals:**
- gettext/pybabel as the only catalog backend; .po files as the maintained
  translation source, .mo compiled and committed.
- Identical observable behavior: same languages, same fallback, same BKP
  title display, same preference handling.

**Non-Goals:**
- No new languages, no plural forms, no translation UI.
- No build-system hook to compile .mo automatically (editable install);
  .mo files are committed and regenerated manually per the documented
  workflow.

## Decisions

### 1. Two gettext domains
- Domain `pinke` (UI): msgid = English source text, `de/LC_MESSAGES/pinke.po`
  holds the German msgstrs. English needs no catalog — gettext returns the
  msgid.
- Domain `pinke-bkp` (BKP titles): msgid = official German title (the
  wording already stored in the database and in `bkp_seed.py`),
  `en/LC_MESSAGES/pinke-bkp.po` holds the English msgstrs. German needs no
  catalog — the msgid is the German title. This inverts the source language
  for this domain only, which matches the data: the official wording is
  German.

### 2. BKP lookup by stored title instead of by code
`localized_entry_title` passes the entry's stored (German) description to
the BKP domain lookup instead of consulting a code-keyed dict. This makes
`bkp_seed_en.py` redundant — it is deleted and its glossary moves into
`pinke-bkp.po` (msgid = German title, msgstr = English). Behavior is
identical: built-in entries show the translated title when one exists,
user-added entries and user templates keep their stored text (the
`is_builtin` guard remains so user data is never looked up).

### 3. Runtime loading with caching
`i18n.py` loads catalogs via `gettext.translation(..., fallback=True)` and
caches them per (domain, language). `set_language()` only switches the
active language code; `tr()`/`trf()`/`bkp_tr()` resolve through the cached
translation objects. Unsupported codes fall back to English as before.

### 4. Extraction completeness via a no-op declaration function
`i18n.py` declares the msgids that are looked up through variables
(`"top level"`, `"project name"`, `"description"`, `"quantity"`,
`"unit price"`) in a never-called function of no-op `tr()` calls, so
`pybabel extract -k tr -k trf` (configured in `babel.cfg`) emits a complete
.pot and `pybabel update` never obsoletes a live msgid.

### 5. Catalog files committed, workflow documented
`src/pinke/locale/` holds `pinke.pot`, `de/LC_MESSAGES/pinke.po(.mo)`, and
`en/LC_MESSAGES/pinke-bkp.po(.mo)`. The .po files are the maintained
source; .mo files are compiled with `pybabel compile` and committed because
the editable install has no build hook. The extract/update/compile
commands go into AGENTS.md; `pyproject.toml` declares the locale files as
package data and Babel in the test extras. The BKP .po is generated from
the seed glossary once (msgids come from seed data, not from source
calls, so pybabel extract does not apply to that domain); future BKP title
additions are made by editing `pinke-bkp.po` alongside `bkp_seed.py`.

## Risks / Trade-offs

- [Risk] A msgid looked up via a variable and missing from the no-op
  declaration becomes obsolete on the next `pybabel update` and silently
  stops translating → Mitigation: a test asserts that every msgid used in
  the source (extracted .pot) is present and non-obsolete in `de.po`, and
  the AGENTS.md workflow includes the extract/update/compile cycle.
- [Risk] Forgotten `pybabel compile` after a .po edit leaves stale .mo →
  Mitigation: documented workflow; tests read the compiled .mo, so a stale
  .mo fails tests when translations change.
- [Trade-off] Binary .mo files in git → accepted; they are generated
  artifacts kept in sync by the documented command.

## Migration Plan

One-time migration: existing dict catalogs are transferred into the .po
files (UI: `CATALOGS[de]` → `pinke.po` msgstrs; BKP: glossary →
`pinke-bkp.po`), then the dicts and `bkp_seed_en.py` are deleted. No data
or preference migration; behavior is unchanged.
