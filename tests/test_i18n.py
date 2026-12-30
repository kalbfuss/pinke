"""Tests for the i18n module: gettext lookup, fallback, and language resolution."""
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest
from babel.messages.extract import extract_from_dir
from babel.messages.pofile import read_po

from PySide6.QtCore import QLocale, QSettings

from pinke.i18n import (
    DECIMAL_SEPARATOR_SETTING_KEY,
    DECIMALS_SETTING_KEY,
    DEFAULT_DECIMALS,
    DEFAULT_THOUSANDS_SEPARATOR,
    ENGLISH,
    FALLBACK_LANGUAGE,
    GERMAN,
    GROUP_SEPARATOR_SETTING_KEY,
    LOCALE_DIR,
    MAX_DECIMALS,
    SYSTEM,
    THOUSANDS_SEPARATOR_SETTING_KEY,
    UI_DOMAIN,
    amount_locale,
    available_languages,
    bkp_tr,
    current_decimals,
    current_language,
    current_thousands_separator,
    decimal_separator_override,
    format_number,
    format_timestamp,
    group_separator_override,
    language_choices,
    resolve_language,
    resolve_number_format,
    set_language,
    set_number_format,
    tr,
    trf,
)

SOURCE_DIR = Path(__file__).resolve().parent.parent / "src" / "pinke"


def test_tr_returns_source_text_in_english():
    assert tr("Projects") == "Projects"


def test_tr_uses_the_german_catalog():
    set_language(GERMAN)
    assert tr("Projects") == "Projekte"


def test_cbs_entry_type_labels_use_the_german_catalog():
    set_language(GERMAN)
    assert [tr(text) for text in ("Type", "Direct", "Indirect", "Reserves")] == [
        "Typ",
        "Direkt",
        "Indirekt",
        "Reserven",
    ]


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


def test_number_format_defaults():
    """The defaults are 0 decimals with the thousands separator enabled."""
    assert current_decimals() == DEFAULT_DECIMALS == 0
    assert current_thousands_separator() is True
    assert DEFAULT_THOUSANDS_SEPARATOR is True


def test_set_number_format_clamps_decimals():
    set_number_format(99, False)
    assert current_decimals() == MAX_DECIMALS
    assert current_thousands_separator() is False
    set_number_format(-3, True)
    assert current_decimals() == 0
    assert current_thousands_separator() is True


def test_amount_locale_uses_language_separators():
    """The separators come from the language, not from the preference."""
    set_language(ENGLISH)
    locale = amount_locale()
    assert locale.decimalPoint() == "."
    assert locale.groupSeparator() == ","
    set_language(GERMAN)
    locale = amount_locale()
    assert locale.decimalPoint() == ","
    assert locale.groupSeparator() == "."


def test_format_timestamp_none_renders_empty():
    """A missing timestamp renders as an empty string (panels show a dash)."""
    assert format_timestamp(None) == ""


def test_format_timestamp_follows_the_language_locale(monkeypatch):
    """Timestamps render in local time with the active language's short format."""
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    moment = datetime(2026, 12, 29, 13, 5, tzinfo=timezone.utc)

    set_language(ENGLISH)
    # Qt renders a narrow no-break space ( ) before the AM/PM marker
    assert format_timestamp(moment) == "12/29/26 1:05 PM UTC"

    set_language(GERMAN)
    assert format_timestamp(moment) == "29.12.26 13:05 UTC"


def test_format_timestamp_converts_utc_to_local_time(monkeypatch):
    """A UTC timestamp is shown in the system's local timezone, with the zone."""
    monkeypatch.setenv("TZ", "Europe/Zurich")  # CET = UTC+1 in December
    time.tzset()
    moment = datetime(2026, 12, 29, 13, 5, tzinfo=timezone.utc)
    set_language(GERMAN)
    assert format_timestamp(moment) == "29.12.26 14:05 CET"
    set_language(ENGLISH)
    assert format_timestamp(moment) == "12/29/26 2:05 PM CET"


def test_amount_locale_omits_group_separator_when_disabled():
    set_number_format(2, False)
    locale = amount_locale()
    assert bool(locale.numberOptions() & QLocale.NumberOption.OmitGroupSeparator)
    assert locale.toString(1234567.891, "f", 2) == "1234567.89"
    set_number_format(2, True)
    assert amount_locale().toString(1234567.891, "f", 2) == "1,234,567.89"


def test_resolve_number_format_defaults(tmp_path):
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    assert resolve_number_format(settings) == (DEFAULT_DECIMALS, True, None, None)


def test_resolve_number_format_reads_saved_values_across_ini_roundtrip(tmp_path):
    """Saved values are read back, including string-typed INI roundtrips."""
    path = str(tmp_path / "settings.ini")
    settings = QSettings(path, QSettings.IniFormat)
    settings.setValue(DECIMALS_SETTING_KEY, 3)
    settings.setValue(THOUSANDS_SEPARATOR_SETTING_KEY, False)
    settings.setValue(DECIMAL_SEPARATOR_SETTING_KEY, ".")
    settings.setValue(GROUP_SEPARATOR_SETTING_KEY, " ")
    settings.sync()
    reloaded = QSettings(path, QSettings.IniFormat)
    assert resolve_number_format(reloaded) == (3, False, ".", " ")
    reloaded.setValue(THOUSANDS_SEPARATOR_SETTING_KEY, "false")
    assert resolve_number_format(reloaded) == (3, False, ".", " ")


def test_resolve_number_format_empty_separators_mean_locale(tmp_path):
    """Empty stored separator values resolve to None (follow the locale)."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(DECIMAL_SEPARATOR_SETTING_KEY, "")
    settings.setValue(GROUP_SEPARATOR_SETTING_KEY, "")
    assert resolve_number_format(settings) == (DEFAULT_DECIMALS, True, None, None)


def test_resolve_number_format_malformed_falls_back_to_defaults(tmp_path):
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(DECIMALS_SETTING_KEY, "not-a-number")
    settings.setValue(THOUSANDS_SEPARATOR_SETTING_KEY, None)
    assert resolve_number_format(settings) == (DEFAULT_DECIMALS, False, None, None)


def test_separator_overrides_default_to_none():
    assert decimal_separator_override() is None
    assert group_separator_override() is None


def test_set_number_format_stores_separator_overrides():
    set_number_format(2, True, ".", "'")
    assert decimal_separator_override() == "."
    assert group_separator_override() == "'"
    set_number_format(0, True)
    assert decimal_separator_override() is None
    assert group_separator_override() is None


def test_format_number_applies_decimal_override():
    """A custom decimal separator replaces the locale's in the rendered text."""
    set_language(ENGLISH)
    set_number_format(2, True, ",", None)
    try:
        assert format_number(1234567.891) == "1,234,567,89"
    finally:
        set_number_format(0, True)


def test_format_number_applies_group_override_before_decimal():
    """Group replacement runs first, so a custom decimal equal to the locale's
    group separator cannot clobber already-replaced group separators."""
    set_language(GERMAN)  # locale: group ".", decimal ","
    set_number_format(2, True, ".", ",")
    try:
        assert format_number(1234567.891) == "1,234,567.89"
    finally:
        set_language(ENGLISH)
        set_number_format(0, True)


def test_format_number_group_override_with_zero_decimals():
    """With 0 decimals only the group separator is replaced (no decimal point)."""
    set_language(ENGLISH)
    set_number_format(0, True, None, " ")
    try:
        assert format_number(1234567.891) == "1 234 568"
    finally:
        set_number_format(0, True)


def test_format_number_group_override_ignored_when_separator_disabled():
    """With the thousands separator off, no group character is rendered."""
    set_language(ENGLISH)
    set_number_format(2, False, None, "'")
    try:
        assert format_number(1234567.891) == "1234567.89"
    finally:
        set_number_format(0, True)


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


def test_resolve_rounding_amount_defaults_and_fallbacks(tmp_path):
    """The rounding resolver defaults to 5000 and falls back on bad values."""
    from PySide6.QtCore import QSettings

    from pinke.i18n import (
        DEFAULT_ROUNDING,
        ROUNDING_SETTING_KEY,
        resolve_rounding_amount,
    )

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    assert resolve_rounding_amount(settings) == DEFAULT_ROUNDING == 5000

    settings.setValue(ROUNDING_SETTING_KEY, 2500)
    assert resolve_rounding_amount(settings) == 2500

    settings.setValue(ROUNDING_SETTING_KEY, "abc")
    assert resolve_rounding_amount(settings) == DEFAULT_ROUNDING

    settings.setValue(ROUNDING_SETTING_KEY, 0)
    assert resolve_rounding_amount(settings) == DEFAULT_ROUNDING
