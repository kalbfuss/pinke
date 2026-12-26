# Proposal: i18n-gettext-pybabel

## Why

The homegrown dictionary catalogs in `pinke/i18n.py` work but are not a
standard workflow: translators cannot use PO tools, there is no extraction
of translatable strings from the source, and plural/context features are
missing. gettext with pybabel is the standard Python i18n toolchain and
keeps translations in reviewable .po files.

## What Changes

- `pinke/i18n.py` is rebuilt on `gettext`: `tr()`/`trf()` look msgids up in
  compiled .mo catalogs instead of Python dicts. Language resolution,
  preference storage, and the English fallback (gettext returns the msgid
  when no translation exists) are unchanged.
- UI translations move to the gettext domain `pinke`:
  `src/pinke/locale/de/LC_MESSAGES/pinke.po` (msgid = English source text,
  msgstr = German). English needs no catalog — the msgids are English.
- The built-in BKP titles move to a separate domain `pinke-bkp`:
  `src/pinke/locale/en/LC_MESSAGES/pinke-bkp.po` (msgid = official German
  title, msgstr = English translation). `bkp_seed_en.py` is removed;
  `localized_entry_title` looks the stored German title up in the BKP
  domain instead of a code-keyed dict.
- .po files are the maintained source; .mo files are compiled with pybabel
  and committed (the editable install has no build hook). The
  extract/update/compile workflow is documented in AGENTS.md.
- Msgids that are looked up through variables (field names, the
  `TOP_LEVEL_LABEL` constant) are declared in a no-op extraction function
  so `pybabel extract` finds them.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `internationalization`: the translation-storage requirement now states
  that translations are maintained in gettext .po files compiled with
  pybabel (UI domain `pinke`, BKP domain `pinke-bkp`).

## Impact

- `src/pinke/i18n.py`: rewritten on gettext (no more `CATALOGS` dicts).
- `src/pinke/cbs.py`: `localized_entry_title` uses the BKP gettext domain.
- `src/pinke/bkp_seed_en.py`: deleted (replaced by `pinke-bkp.po`).
- `src/pinke/locale/`: new .pot/.po/.mo catalogs; `babel.cfg` at the root;
  `pyproject.toml` gains package-data for the locale files and Babel in
  the test extras.
- `tests/test_i18n.py`, `tests/test_cbs.py`: rewritten for gettext
  catalogs; behavior tests elsewhere unchanged.
- `AGENTS.md`: pybabel workflow commands documented.
