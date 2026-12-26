# Spec Delta

## MODIFIED Requirements

### Requirement: Translate all user-visible texts
The system SHALL route every user-visible text — menu and action labels,
toolbar tooltips, tab titles, table headers, dialog texts, and validation
and error messages — through the translation lookup, so that no screen
shows a hard-coded untranslated string. Translations SHALL be maintained
in gettext .po files per language (domain `pinke`, msgid = English source
text) and compiled to .mo files with pybabel.

#### Scenario: Switching to German translates the whole UI
- **WHEN** the active language is German
- **THEN** menus, toolbar tooltips, tab titles, table headers, dialogs, and error messages appear in German

#### Scenario: Missing translation falls back to the English source text
- **WHEN** a text has no entry in the active language's catalog
- **THEN** the English source text is shown for that text

### Requirement: Show built-in BKP titles in the active language
The system SHALL keep the official German wording of the built-in BKP
template's entry titles and SHALL also provide an English translation of
each title; the entry lists and pickers SHALL display the titles in the
active language. The translations SHALL be maintained in the gettext
domain `pinke-bkp` with the official German titles as msgids. User-created
templates, projects, and line items SHALL NOT be translated.

#### Scenario: Browsing the built-in template in German
- **WHEN** the active language is German and the user opens the built-in BKP template
- **THEN** the entry titles appear in their official German wording

#### Scenario: Browsing the built-in template in English
- **WHEN** the active language is English and the user opens the built-in BKP template
- **THEN** the entry titles appear in their English translation

#### Scenario: User data stays untranslated
- **WHEN** the active language changes
- **THEN** project names, line-item descriptions, and user template names keep their original text
