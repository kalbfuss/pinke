"""Internationalization (i18n) for pinke: gettext catalogs and language resolution.

English source strings are the message keys of the ``pinke`` domain:
``tr()`` looks the active language's compiled catalog up and falls back to
the English source text when a translation is missing, so English is both
the source and the fallback language. The ``pinke-bkp`` domain translates
the built-in BKP titles; its msgids are the official German titles (the
wording stored in the database), with English msgstrs in
``en/LC_MESSAGES/pinke-bkp.po`` — German needs no catalog there because the
msgid already is the German title.

Catalogs live in ``src/pinke/locale/``: the .po files are the maintained
translation source, the .mo files are compiled with ``pybabel compile`` and
committed (see AGENTS.md for the extract/update/compile workflow). New
languages are added by adding a catalog directory; new translations by
editing the .po files and recompiling.
"""
from __future__ import annotations

import gettext
from pathlib import Path

from PySide6.QtCore import QLocale

SYSTEM = "system"
"""Preference value meaning: follow the operating system's locale."""

ENGLISH = "en"
GERMAN = "de"
FALLBACK_LANGUAGE = ENGLISH

LANGUAGE_SETTING_KEY = "i18n/language"
"""QSettings key of the persisted language preference."""

UI_DOMAIN = "pinke"
"""gettext domain of the user-interface texts (msgid = English source)."""

BKP_DOMAIN = "pinke-bkp"
"""gettext domain of the built-in BKP titles (msgid = German title)."""

LOCALE_DIR = Path(__file__).resolve().parent / "locale"
"""Directory holding the gettext catalogs (<lang>/LC_MESSAGES/<domain>.mo)."""

LANGUAGE_ENDONYMS: dict[str, str] = {
    ENGLISH: "English",
    GERMAN: "Deutsch",
}
"""Display names of the available languages (each language names itself)."""

_active_language = ENGLISH
_translations: dict[tuple[str, str], gettext.NullTranslations] = {}


def _catalog_exists(domain: str, language: str) -> bool:
    """Whether a compiled catalog exists for the given domain and language."""
    return (LOCALE_DIR / language / "LC_MESSAGES" / f"{domain}.mo").is_file()


def available_languages() -> list[str]:
    """Language codes with a compiled UI catalog, plus English (the source).

    English needs no catalog — gettext returns the msgid — so it is always
    available; every other language needs a compiled ``pinke.mo``.
    """
    codes = [ENGLISH]
    if LOCALE_DIR.is_dir():
        for path in sorted(LOCALE_DIR.iterdir()):
            if path.is_dir() and path.name != ENGLISH and _catalog_exists(UI_DOMAIN, path.name):
                codes.append(path.name)
    return codes


def _translation(domain: str, language: str) -> gettext.NullTranslations:
    """The cached gettext translation for the given domain and language.

    ``fallback=True`` yields a msgid-passthrough when no catalog exists,
    which provides the English (source-language) fallback for free.
    """
    key = (domain, language)
    if key not in _translations:
        _translations[key] = gettext.translation(
            domain, localedir=LOCALE_DIR, languages=[language], fallback=True
        )
    return _translations[key]


def set_language(code: str) -> None:
    """Set the active language; unsupported codes fall back to English."""
    global _active_language
    _active_language = code if code in available_languages() else FALLBACK_LANGUAGE


def current_language() -> str:
    """The active language code."""
    return _active_language


LANGUAGE_LOCALES: dict[str, QLocale] = {
    ENGLISH: QLocale(QLocale.Language.English),
    GERMAN: QLocale(QLocale.Language.German),
}
"""The QLocale matching each supported interface language."""


def amount_locale() -> QLocale:
    """The locale for number formatting in the active interface language.

    Falls back to the C locale (dot decimal separator) for languages without
    a mapping, matching the English source-text fallback.
    """
    locale = QLocale(LANGUAGE_LOCALES.get(current_language(), QLocale(QLocale.Language.C)))
    locale.setNumberOptions(QLocale.NumberOption.OmitGroupSeparator)
    return locale


def tr(text: str) -> str:
    """Translate an English source text; fall back to the source text itself.

    The empty text is returned unchanged: gettext reserves the empty msgid
    for the catalog header and would return the header metadata for it.
    """
    if not text:
        return text
    return _translation(UI_DOMAIN, _active_language).gettext(text)


def trf(text: str, **fields: object) -> str:
    """Translate a pattern text and format it with the given named fields."""
    return tr(text).format(**fields)


def bkp_tr(text: str) -> str:
    """Translate a built-in BKP title (msgid = German title).

    Falls back to the German title itself when the active language has no
    translation for it — which is always the case for German, whose catalog
    would only contain identity mappings. The empty text is returned
    unchanged: gettext reserves the empty msgid for the catalog header.
    """
    if not text:
        return text
    return _translation(BKP_DOMAIN, _active_language).gettext(text)


def resolve_language(preference: str, system_locale: str) -> str:
    """Resolve the effective language from a saved preference and the system locale.

    An explicit language choice wins; ``SYSTEM`` follows the system locale's
    language part when a catalog exists for it; anything unsupported falls
    back to English.
    """
    if preference in available_languages():
        return preference
    if preference == SYSTEM:
        language = system_locale.replace("-", "_").split("_")[0].lower()
        if language in available_languages():
            return language
    return FALLBACK_LANGUAGE


def language_choices() -> list[tuple[str, str]]:
    """Language picker choices as (preference value, display label), system first.

    Language names are endonyms (each language names itself); only the
    "System language" label is translated.
    """
    choices = [(SYSTEM, tr("System language"))]
    for code in available_languages():
        choices.append((code, LANGUAGE_ENDONYMS.get(code, code)))
    return choices


def _declare_variable_msgids() -> None:
    """Declare msgids that are looked up through variables, for extraction.

    Never called: ``pybabel extract`` only finds literal string arguments of
    the configured keywords, so the field names passed as ``tr(field_name)``,
    the ``TOP_LEVEL_LABEL`` constant, and the table header lists passed to
    ``make_table`` would otherwise be missing from the .pot and turn obsolete
    on the next ``pybabel update`` (obsolete msgids are dropped from the
    compiled .mo and silently stop translating).
    """
    tr("top level")
    tr("project name")
    tr("folder name")
    tr("subproject name")
    tr("phase name")
    tr("quantity")
    tr("unit price")
    tr("Project")
    tr("Total")
    tr("Template")
    tr("Kind")
    # subprojects tree headers, looked up via the header list passed to ConfiguredTree
    tr("Pos.")
    # line-item table headers, looked up via the ITEM_COLUMNS registry
    tr("CBS code")
    tr("Description")
    tr("Qty")
    tr("Unit price")
    tr("Currency")
    tr("Total in local currency")
    tr("buy price")
    tr("sell price")
    # exchange-rate table headers, looked up via make_table's header list
    tr("Buy price")
    tr("Sell price")
    # storage error patterns passed as variables to Storage._commit_unique
    tr("template name {name!r} already exists")
    tr("code {code!r} already exists in this template")
    # seed labels of the units of measure, translated via tr(unit.label)
    tr("Work hours")
    tr("Pieces")
