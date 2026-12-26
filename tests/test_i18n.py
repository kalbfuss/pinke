"""Tests for the i18n module: lookup, fallback, and language resolution."""
import pytest

from pinke.i18n import (
    CATALOGS,
    ENGLISH,
    FALLBACK_LANGUAGE,
    GERMAN,
    SYSTEM,
    current_language,
    language_choices,
    resolve_language,
    set_language,
    tr,
    trf,
)


@pytest.fixture(autouse=True)
def reset_language():
    """Restore English after each test that changes the active language."""
    yield
    set_language(ENGLISH)


def test_tr_returns_source_text_without_catalog_entry():
    assert tr("Projects") == "Projects"


def test_tr_uses_the_active_catalog(monkeypatch):
    monkeypatch.setitem(CATALOGS[GERMAN], "Projects", "Projekte")
    set_language(GERMAN)
    assert tr("Projects") == "Projekte"


def test_tr_falls_back_to_source_for_missing_translation():
    set_language(GERMAN)
    assert tr("untranslated text") == "untranslated text"


def test_set_language_rejects_unsupported_codes():
    set_language("fr")
    assert current_language() == FALLBACK_LANGUAGE


def test_trf_formats_named_fields(monkeypatch):
    monkeypatch.setitem(
        CATALOGS[GERMAN], "{field} must not be empty", "{field} darf nicht leer sein"
    )
    set_language(GERMAN)
    assert trf("{field} must not be empty", field="Projektname") == (
        "Projektname darf nicht leer sein"
    )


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
