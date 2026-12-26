# Tasks

## 1. gettext backend and catalogs

- [x] 1.1 Rewrite `src/pinke/i18n.py` on gettext: `tr()`/`trf()`/`bkp_tr()` resolve through cached `gettext.translation` objects per domain, `set_language()`/`current_language()`/`resolve_language()`/`language_choices()` keep their signatures, unsupported codes fall back to English, and a never-called declaration function lists the variable-looked-up msgids for extraction; add `babel.cfg` (keywords `tr`, `trf`) and Babel to the test extras in `pyproject.toml`.
- [x] 1.2 Generate the catalogs: `pybabel extract` into `src/pinke/locale/pinke.pot`, create `de/LC_MESSAGES/pinke.po` and fill its msgstrs from the existing German dict catalog, generate `en/LC_MESSAGES/pinke-bkp.po` (msgid = German title, msgstr = English) from the existing BKP glossary, compile both domains with `pybabel compile`, and verify with a test that no live msgid is obsolete in `de.po` and that every seed title is a msgid in the BKP catalog.

## 2. BKP domain migration

- [x] 2.1 Switch `cbs.localized_entry_title` to the `pinke-bkp` gettext domain (lookup by stored German title, `is_builtin` guard kept) and delete `src/pinke/bkp_seed_en.py`; verify the existing behavior tests (built-in titles in both languages, user data untranslated) still pass.
- [x] 2.2 Rewrite `tests/test_i18n.py` for gettext (real compiled catalogs: German lookup, English msgid passthrough, missing-msgid fallback, resolution, choices, BKP domain) and update `tests/test_cbs.py` (catalog coverage via the compiled BKP catalog instead of the deleted glossary module).

## 3. Packaging and documentation

- [x] 3.1 Declare the locale files as package data in `pyproject.toml` and document the pybabel extract/update/compile workflow plus the .po-source/.mo-committed rule in `AGENTS.md`; verify `python -m pytest` still passes and the app imports cleanly.

## 4. Integration check

- [x] 4.1 Run the full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass; run `openspec validate i18n-gettext-pybabel --strict` and confirm it is valid.

## Workflow follow-up

- Make exactly one git commit at the very end covering implementation, spec sync, and archive together; its message references the change name (e.g. `refactor: i18n-gettext-pybabel ...`).
