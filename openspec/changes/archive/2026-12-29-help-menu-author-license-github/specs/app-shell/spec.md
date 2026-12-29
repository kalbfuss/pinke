# app-shell Delta

## MODIFIED Requirements

### Requirement: Menu bar with dropdown menus
The system SHALL show a native menu bar (QMenuBar) at the top of the main
window with the menus File, CBS, and Help. Each menu opens as a dropdown
list of actions: File offers New project, Preferences…, and Quit; CBS
offers CBS templates; Help offers About, License…, and Project on GitHub.
New project opens the project detail panel below the overview table in
new-project mode; Preferences… opens the Preferences dialog; CBS templates
opens or focuses the CBS overview tab; License… shows the license notice;
Project on GitHub opens the project page in the system browser.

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
- **THEN** a dialog is shown with the application name, version, description, and the author line "Author: Bernd Kalbfuss (Langweiler) <kalbfuss@gmx.net>"

#### Scenario: License and project page in the Help menu
- **WHEN** the user picks License… in the Help menu
- **THEN** a dialog names the license (GNU General Public License v3.0 only, GPL-3.0-only) and points to the full license text
- **WHEN** the user picks Project on GitHub in the Help menu
- **THEN** https://github.com/kalbfuss/pinke is opened in the system web browser
