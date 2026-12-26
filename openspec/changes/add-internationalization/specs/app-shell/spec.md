# Spec Delta

## MODIFIED Requirements

### Requirement: Localized user interface
The system SHALL display all user-visible labels, buttons, and messages in
the active interface language chosen in the Preferences dialog (system
language by default, English as fallback) instead of hard-coded English.

#### Scenario: Inspecting visible text
- **WHEN** any screen of the application is displayed
- **THEN** every visible label, button, and message is in the active interface language

#### Scenario: Default language
- **WHEN** the user has never chosen a language
- **THEN** the visible texts follow the system language, falling back to English for unsupported locales

### Requirement: Menu bar with dropdown menus
The system SHALL show a native menu bar (QMenuBar) at the top of the main
window with the menus File, CBS, and Help. Each menu opens as a dropdown
list of actions: File offers New project, Preferences…, and Quit; CBS
offers CBS templates; Help offers About. New project opens the Add project
dialog; Preferences… opens the Preferences dialog; CBS templates opens or
focuses the CBS overview tab.

#### Scenario: Opening a menu
- **WHEN** the user activates a menu in the menu bar (e.g. CBS)
- **THEN** a dropdown with that menu's actions is shown

#### Scenario: Menu actions navigate
- **WHEN** the user picks "CBS templates" in the CBS menu, "New project" in the File menu, or "Preferences…" in the File menu
- **THEN** the CBS overview tab is opened or focused, the Add project dialog is shown, or the Preferences dialog is shown

#### Scenario: Quit and About
- **WHEN** the user picks Quit in the File menu
- **THEN** the application closes
- **WHEN** the user picks About in the Help menu
- **THEN** a dialog with application information is shown

## RENAMED Requirements

- FROM: `### Requirement: English user interface`
- TO: `### Requirement: Localized user interface`
