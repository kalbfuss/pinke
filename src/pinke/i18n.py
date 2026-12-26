"""Internationalization (i18n) for pinke: message catalogs and language resolution.

English source strings are the message keys: ``tr()`` looks the active
language's catalog up and falls back to the English source text when a
translation is missing, so English is both the source and the fallback
language. New languages are added by adding a catalog to ``CATALOGS``; new
translations by extending an existing catalog. Texts with dynamic values are
patterns with named ``{placeholders}`` and go through ``trf()``.
"""
from __future__ import annotations

SYSTEM = "system"
"""Preference value meaning: follow the operating system's locale."""

ENGLISH = "en"
GERMAN = "de"
FALLBACK_LANGUAGE = ENGLISH

LANGUAGE_SETTING_KEY = "i18n/language"
"""QSettings key of the persisted language preference."""

CATALOGS: dict[str, dict[str, str]] = {
    ENGLISH: {},
    GERMAN: {
        # app shell: menus, tabs, toolbar
        "File": "Datei",
        "New project": "Neues Projekt",
        "Preferences…": "Einstellungen…",
        "Quit": "Beenden",
        "CBS": "CBS",
        "CBS templates": "CBS-Vorlagen",
        "Help": "Hilfe",
        "About": "Über",
        "About pinke": "Über pinke",
        "Project cost estimation software": "Software zur Projektkostenschätzung",
        "Add project": "Projekt hinzufügen",
        "Add item": "Position hinzufügen",
        "Edit item": "Position bearbeiten",
        "Delete": "Löschen",
        "New": "Neu",
        "Rename": "Umbenennen",
        "Open": "Öffnen",
        "Save": "Speichern",
        "Up": "Nach oben",
        "Down": "Nach unten",
        "In": "Einrücken",
        "Out": "Ausrücken",
        "Actions": "Aktionen",
        # project overview and detail screens
        "Projects": "Projekte",
        "No projects yet": "Noch keine Projekte vorhanden",
        "Project": "Projekt",
        "Total": "Gesamt",
        "Total: {amount}": "Gesamt: {amount}",
        "CBS code": "CBS-Code",
        "Description": "Beschreibung",
        "Qty": "Menge",
        "Unit price": "Einzelpreis",
        "select a project first": "Zuerst ein Projekt auswählen",
        "select a line item first": "Zuerst eine Position auswählen",
        "Delete project": "Projekt löschen",
        'Delete "{name}" and all its line items?': (
            "„{name}“ und alle seine Positionen löschen?"
        ),
        # CBS screens
        "Template": "Vorlage",
        "Kind": "Art",
        "Template name": "Vorlagenname",
        "{name} (built-in)": "{name} (integriert)",
        "built-in": "integriert",
        "user": "Benutzer",
        "select a template first": "Zuerst eine Vorlage auswählen",
        "Code": "Code",
        "top level": "Oberste Ebene",
        "select an entry first": "Zuerst einen Eintrag auswählen",
        # dialogs
        "Project name": "Projektname",
        "Name": "Name",
        "CBS template": "CBS-Vorlage",
        "Price": "Preis",
        "line item does not exist": "Position existiert nicht",
        "Preferences": "Einstellungen",
        "Language": "Sprache",
        "System language": "Systemsprache",
        # validation messages and field names
        "{field} must not be empty": "{field} darf nicht leer sein",
        "{field} must be a number": "{field} muss eine Zahl sein",
        "quantity must be greater than zero": "Die Menge muss größer als null sein",
        "unit price must not be negative": "Der Einzelpreis darf nicht negativ sein",
        "template name must not be empty": "Der Vorlagenname darf nicht leer sein",
        "CBS code must not be empty": "Der CBS-Code darf nicht leer sein",
        "CBS code {code!r} is not an entry of the project's template": (
            "Der CBS-Code {code!r} ist kein Eintrag der CBS-Vorlage des Projekts"
        ),
        "CBS entry cannot be its own parent": (
            "Ein CBS-Eintrag kann nicht sein eigenes Elternelement sein"
        ),
        "CBS parent entry does not exist in this template": (
            "Der CBS-Elterneintrag existiert nicht in dieser Vorlage"
        ),
        "CBS parent reference would create a cycle": (
            "Die CBS-Elternreferenz würde einen Zyklus erzeugen"
        ),
        "project name": "Projektname",
        "description": "Beschreibung",
        "quantity": "Menge",
        "unit price": "Einzelpreis",
        # storage messages
        "built-in CBS template is missing": "Die integrierte CBS-Vorlage fehlt",
        "project does not exist": "Das Projekt existiert nicht",
        "template name {name!r} already exists": (
            "Der Vorlagenname {name!r} existiert bereits"
        ),
        "built-in CBS template cannot be deleted": (
            "Die integrierte CBS-Vorlage kann nicht gelöscht werden"
        ),
        "template does not exist": "Die Vorlage existiert nicht",
        "code {code!r} already exists in this template": (
            "Der Code {code!r} existiert bereits in dieser Vorlage"
        ),
        "entry does not exist": "Der Eintrag existiert nicht",
        "project has no CBS template": "Das Projekt hat keine CBS-Vorlage",
        "project's CBS template does not exist": (
            "Die CBS-Vorlage des Projekts existiert nicht"
        ),
    },
}
"""Message catalogs per language code: English source string -> translation."""

_active_language = ENGLISH


def set_language(code: str) -> None:
    """Set the active language; unsupported codes fall back to English."""
    global _active_language
    _active_language = code if code in CATALOGS else FALLBACK_LANGUAGE


def current_language() -> str:
    """The active language code."""
    return _active_language


def tr(text: str) -> str:
    """Translate an English source text; fall back to the source text itself."""
    return CATALOGS.get(_active_language, {}).get(text, text)


def trf(text: str, **fields: object) -> str:
    """Translate a pattern text and format it with the given named fields."""
    return tr(text).format(**fields)


def resolve_language(preference: str, system_locale: str) -> str:
    """Resolve the effective language from a saved preference and the system locale.

    An explicit language choice wins; ``SYSTEM`` follows the system locale's
    language part when a catalog exists for it; anything unsupported falls
    back to English.
    """
    if preference in CATALOGS:
        return preference
    if preference == SYSTEM:
        language = system_locale.replace("-", "_").split("_")[0].lower()
        if language in CATALOGS:
            return language
    return FALLBACK_LANGUAGE


def language_choices() -> list[tuple[str, str]]:
    """Language picker choices as (preference value, display label), system first.

    Language names are endonyms (each language names itself); only the
    "System language" label is translated.
    """
    return [
        (SYSTEM, tr("System language")),
        (ENGLISH, "English"),
        (GERMAN, "Deutsch"),
    ]
