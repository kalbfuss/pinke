"""Tests for the i18n module: gettext lookup, fallback, and language resolution."""
from pathlib import Path

import pytest
from babel.messages.extract import extract_from_dir
from babel.messages.pofile import read_po

from pinke.i18n import (
    ENGLISH,
    FALLBACK_LANGUAGE,
    GERMAN,
    LOCALE_DIR,
    SYSTEM,
    UI_DOMAIN,
    available_languages,
    bkp_tr,
    current_language,
    language_choices,
    resolve_language,
    set_language,
    tr,
    trf,
)

SOURCE_DIR = Path(__file__).resolve().parent.parent / "src" / "pinke"


@pytest.fixture(autouse=True)
def reset_language():
    """Restore English after each test that changes the active language."""
    yield
    set_language(ENGLISH)


def test_tr_returns_source_text_in_english():
    assert tr("Projects") == "Projects"


def test_tr_uses_the_german_catalog():
    set_language(GERMAN)
    assert tr("Projects") == "Projekte"


def test_tr_falls_back_to_source_for_missing_translation():
    set_language(GERMAN)
    assert tr("untranslated text") == "untranslated text"


def test_set_language_rejects_unsupported_codes():
    set_language("fr")
    assert current_language() == FALLBACK_LANGUAGE


def test_trf_formats_named_fields():
    set_language(GERMAN)
    assert trf("{field} must not be empty", field="Projektname") == (
        "Projektname darf nicht leer sein"
    )


def test_bkp_tr_translates_builtin_titles_to_english():
    set_language(ENGLISH)
    assert bkp_tr("Gebäude") == "Building"


def test_bkp_tr_passthrough_in_german():
    """German has no BKP catalog: the msgid already is the German title."""
    set_language(GERMAN)
    assert bkp_tr("Gebäude") == "Gebäude"


def test_bkp_tr_falls_back_to_the_german_title():
    set_language(ENGLISH)
    assert bkp_tr("Eigener Eintrag") == "Eigener Eintrag"


def test_available_languages_offer_english_and_german():
    assert available_languages() == [ENGLISH, GERMAN]


def test_resolve_explicit_choice_wins():
    assert resolve_language(GERMAN, "en_US") == GERMAN
    assert resolve_language(ENGLISH, "de_CH") == ENGLISH


def test_resolve_system_locale_with_catalog():
    assert resolve_language(SYSTEM, "de_CH") == GERMAN
    assert resolve_language(SYSTEM, "de-DE") == GERMAN
    assert resolve_language(SYSTEM, "en_US") == ENGLISH


def test_resolve_unsupported_system_locale_falls_back_to_english():
    assert resolve_language(SYSTEM, "fr_FR") == ENGLISH
    assert resolve_language(SYSTEM, "") == ENGLISH


def test_resolve_unknown_preference_falls_back_to_english():
    assert resolve_language("klingon", "de_CH") == ENGLISH


def test_language_choices_offer_system_english_german():
    choices = language_choices()
    assert [value for value, _label in choices] == [SYSTEM, ENGLISH, GERMAN]
    assert dict(choices)[SYSTEM] == "System language"
    assert dict(choices)[ENGLISH] == "English"
    assert dict(choices)[GERMAN] == "Deutsch"


def test_language_choices_translate_the_system_label():
    set_language(GERMAN)
    assert dict(language_choices())[SYSTEM] == "Systemsprache"


def test_every_source_msgid_is_translated_in_the_german_catalog():
    """The German catalog covers exactly the msgids extractable from source.

    Mirrors ``babel.cfg`` (keywords ``tr``, ``trf``); extraction runs
    in-process so a stale committed .pot cannot hide a missing msgid, and
    msgids looked up through variables must be declared in i18n.py's no-op
    declaration function to be found here.
    """
    extracted = set()
    for _filename, _lineno, message, _comments, _context in extract_from_dir(
        str(SOURCE_DIR), keywords={"tr": None, "trf": None}
    ):
        if isinstance(message, (tuple, list)):  # plural forms: keep the singular
            message = message[0]
        extracted.add(message)

    po_path = LOCALE_DIR / GERMAN / "LC_MESSAGES" / f"{UI_DOMAIN}.po"
    with open(po_path, "rb") as f:
        catalog = read_po(f)

    translated = {message.id for message in catalog if message.id}
    assert not catalog.obsolete, "obsolete msgids are dropped from the .mo"
    assert extracted == translated
    assert all(message.string for message in catalog if message.id)
