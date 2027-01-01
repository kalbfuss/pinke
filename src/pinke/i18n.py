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
from datetime import datetime, timezone

from PySide6.QtCore import QDateTime, QLocale, QSettings

from pinke.resources import locale_dir as _resource_locale_dir

SYSTEM = "system"
"""Preference value meaning: follow the operating system's locale."""

ENGLISH = "en"
GERMAN = "de"
FALLBACK_LANGUAGE = ENGLISH

LANGUAGE_SETTING_KEY = "i18n/language"
"""QSettings key of the persisted language preference."""

DECIMALS_SETTING_KEY = "format/decimals"
"""QSettings key of the persisted decimal-places preference."""

THOUSANDS_SEPARATOR_SETTING_KEY = "format/thousands_separator"
"""QSettings key of the persisted thousands-separator preference."""

CUSTOM_SEPARATORS_SETTING_KEY = "format/custom_separators"
"""QSettings key of the persisted custom-separators preference."""

DECIMAL_SEPARATOR_SETTING_KEY = "format/decimal_separator"
"""QSettings key of the custom decimal separator (empty = follow the locale)."""

GROUP_SEPARATOR_SETTING_KEY = "format/group_separator"
"""QSettings key of the custom group separator (empty = follow the locale)."""

ROUNDING_SETTING_KEY = "format/rounding"
"""QSettings key of the persisted cost-summary rounding amount."""

DEFAULT_DECIMALS = 0
"""Default number of decimal places for displayed cost amounts."""

DEFAULT_THOUSANDS_SEPARATOR = True
"""Default: displayed cost amounts use a group separator."""

DEFAULT_ROUNDING = 5000
"""Default rounding amount for the cost summary (currency-independent)."""

MAX_DECIMALS = 6
"""Upper bound for the decimal places (matches the Preferences spin box)."""

UI_DOMAIN = "pinke"
"""gettext domain of the user-interface texts (msgid = English source)."""

BKP_DOMAIN = "pinke-bkp"
"""gettext domain of the built-in BKP titles (msgid = German title)."""

LOCALE_DIR = _resource_locale_dir()
"""Directory holding the gettext catalogs (<lang>/LC_MESSAGES/<domain>.mo)."""

LANGUAGE_ENDONYMS: dict[str, str] = {
    ENGLISH: "English",
    GERMAN: "Deutsch",
}
"""Display names of the available languages (each language names itself)."""

_active_language = ENGLISH
_active_decimals = DEFAULT_DECIMALS
_active_thousands_separator = DEFAULT_THOUSANDS_SEPARATOR
_active_decimal_separator: str | None = None
_active_group_separator: str | None = None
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


def set_number_format(
    decimals: int,
    thousands_separator: bool,
    decimal_separator: str | None = None,
    group_separator: str | None = None,
) -> None:
    """Set the active number format for displayed amounts.

    ``decimals`` is clamped to 0..MAX_DECIMALS. The separator overrides are
    single characters; None (the default) keeps the locale's character of
    the active language.
    """
    global _active_decimals, _active_thousands_separator
    global _active_decimal_separator, _active_group_separator
    _active_decimals = min(max(int(decimals), 0), MAX_DECIMALS)
    _active_thousands_separator = bool(thousands_separator)
    _active_decimal_separator = decimal_separator
    _active_group_separator = group_separator


def current_decimals() -> int:
    """The active number of decimal places for displayed amounts."""
    return _active_decimals


def current_thousands_separator() -> bool:
    """Whether displayed amounts use a group (thousands) separator."""
    return _active_thousands_separator


def decimal_separator_override() -> str | None:
    """The custom decimal separator, or None when the locale's is used."""
    return _active_decimal_separator


def group_separator_override() -> str | None:
    """The custom group separator, or None when the locale's is used."""
    return _active_group_separator


def _settings_str(settings: QSettings, key: str) -> str | None:
    """A QSettings string value as str|None; empty or missing means None."""
    value = settings.value(key, "")
    if value is None:
        return None
    text = str(value)
    return text if text else None


def resolve_number_format(settings: QSettings) -> tuple[int, bool, str | None, str | None]:
    """Read the persisted number-format preference from QSettings.

    Returns (decimals, thousands_separator, decimal_separator, group_separator);
    missing or malformed values fall back to the defaults (0 decimals,
    separator on, locale separators). INI roundtrips may yield strings for
    the bool, so strings are interpreted case-insensitively.
    """
    try:
        decimals = int(settings.value(DECIMALS_SETTING_KEY, DEFAULT_DECIMALS))
    except (TypeError, ValueError):
        decimals = DEFAULT_DECIMALS
    separator = settings.value(
        THOUSANDS_SEPARATOR_SETTING_KEY, DEFAULT_THOUSANDS_SEPARATOR
    )
    if isinstance(separator, str):
        separator = separator.strip().lower() == "true"
    return (
        decimals,
        bool(separator),
        _settings_str(settings, DECIMAL_SEPARATOR_SETTING_KEY),
        _settings_str(settings, GROUP_SEPARATOR_SETTING_KEY),
    )


def resolve_rounding_amount(settings: QSettings) -> int:
    """Read the persisted cost-summary rounding amount from QSettings.

    Returns an int ≥ 1; missing, malformed, or below-1 values fall back to
    ``DEFAULT_ROUNDING``. The amount is one plain number, independent of
    any currency.
    """
    try:
        amount = int(settings.value(ROUNDING_SETTING_KEY, DEFAULT_ROUNDING))
    except (TypeError, ValueError):
        return DEFAULT_ROUNDING
    return amount if amount >= 1 else DEFAULT_ROUNDING


def amount_locale() -> QLocale:
    """The locale for number formatting in the active interface language.

    Falls back to the C locale (dot decimal separator) for languages without
    a mapping, matching the English source-text fallback. The group separator
    is omitted when the thousands-separator preference is off; the decimal
    separator always follows the language.
    """
    locale = QLocale(LANGUAGE_LOCALES.get(current_language(), QLocale(QLocale.Language.C)))
    if not _active_thousands_separator:
        locale.setNumberOptions(QLocale.NumberOption.OmitGroupSeparator)
    return locale


def format_number(value: float) -> str:
    """Format a number with the active decimals and separator overrides.

    The base rendering comes from the language's locale (decimal places from
    the preference). Custom separator characters replace the locale's: the
    text is split at the locale's decimal point, the locale's group separator
    in the integer part is replaced with the custom group character (group
    first, so a custom decimal character equal to the locale's group separator
    cannot clobber already-replaced groups), and the parts are rejoined with
    the custom decimal character. With 0 decimals no decimal point is
    rendered, so only the group replacement applies.
    """
    locale = amount_locale()
    text = locale.toString(float(value), "f", _active_decimals)
    dec = _active_decimal_separator
    grp = _active_group_separator
    if dec is None and grp is None:
        return text
    head, point, tail = text.partition(locale.decimalPoint())
    if grp is not None:
        head = head.replace(locale.groupSeparator(), grp)
    if not point:
        return head
    return head + (dec if dec is not None else point) + tail


def format_timestamp(value: datetime | None) -> str:
    """Format a UTC timestamp as local date and time in the active language.

    The timestamp is converted to the local timezone with the operating
    system's rules (``astimezone()`` uses the C library, so the OS ``TZ`` is
    honored regardless of Qt's timezone cache) and rendered with the active
    interface language's locale in short format (German e.g. "29.12.26
    14:05", English e.g. "12/29/26, 2:05 PM"), followed by the local
    timezone abbreviation of that moment ("CET", "CEST", "UTC", ...) so the
    zone is visible. ``None`` renders as an empty string (callers show a
    placeholder dash for objects that are not stored yet). Naive datetimes
    are assumed to be UTC.
    """
    if value is None:
        return ""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    locale = QLocale(LANGUAGE_LOCALES.get(current_language(), QLocale(QLocale.Language.C)))
    local = value.astimezone()  # local wall time via the OS timezone rules
    moment = QDateTime(
        local.year, local.month, local.day, local.hour, local.minute, local.second
    )
    zone = local.tzname() or ""
    text = locale.toString(moment, QLocale.FormatType.ShortFormat)
    return f"{text} {zone}" if zone else text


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
    # subprojects tree headers, looked up via the header list passed to ConfiguredTree
    tr("Pos.")
    # line-item table headers, looked up via the ITEM_COLUMNS registry
    tr("CBS code")
    tr("Description")
    tr("Qty")
    tr("Unit price")
    tr("Currency")
    tr("Local total")
    tr("buy price")
    tr("sell price")
    tr("decimal separator")
    tr("group separator")
    # exchange-rate table headers, looked up via make_table's header list
    tr("Buy price")
    tr("Sell price")
    # storage error patterns passed as variables to Storage._commit_unique
    tr("template name {name!r} already exists")
    tr("code {code!r} already exists in this template")
    # seed labels of the units of measure, translated via tr(unit.label)
    tr("Work hours")
    tr("Pieces")
    tr("Volume")
    tr("Area")
    tr("Length")
    tr("Mass")
