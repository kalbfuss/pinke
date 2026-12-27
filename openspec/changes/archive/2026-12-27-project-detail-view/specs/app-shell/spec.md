# Spec Delta

## MODIFIED Requirements

### Requirement: Menu bar with dropdown menus
The system SHALL show a native menu bar (QMenuBar) at the top of the main
window with the menus File, CBS, and Help. Each menu opens as a dropdown
list of actions: File offers New project, Preferences…, and Quit; CBS
offers CBS templates; Help offers About. New project opens the project
detail panel below the overview table in new-project mode; Preferences…
opens the Preferences dialog; CBS templates opens or focuses the CBS
overview tab.

#### Scenario: Opening a menu
- **WHEN** the user activates a menu in the menu bar (e.g. CBS)
- **THEN** a dropdown with that menu's actions is shown

#### Scenario: Menu actions navigate
- **WHEN** the user picks "CBS templates" in the CBS menu, "New project" in the File menu, or "Preferences…" in the File menu
- **THEN** the CBS overview tab is opened or focused, the project detail panel is shown below the overview table, or the Preferences dialog is shown

#### Scenario: Quit and About
- **WHEN** the user picks Quit in the File menu
- **THEN** the application closes
- **WHEN** the user picks About in the Help menu
- **THEN** a dialog with application information is shown
