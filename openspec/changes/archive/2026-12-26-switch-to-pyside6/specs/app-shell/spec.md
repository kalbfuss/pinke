# Delta for app-shell

## MODIFIED Requirements

### Requirement: Consistent behavior across platforms
The system SHALL provide the same core behavior on the desktop platforms Windows, macOS, and Linux.

#### Scenario: Using the app on any supported platform
- **WHEN** the application runs on Windows, macOS, or Linux
- **THEN** launching, project list, navigation, and totals behave identically on all platforms

### Requirement: Modern, friendly appearance
The system SHALL render the application in a modern, friendly, native desktop style provided by Qt (PySide6): native menu bar, toolbar, buttons, tables, input fields, and dialogs on every screen, without custom-drawn chrome.

#### Scenario: Inspecting the chrome of any screen
- **WHEN** any screen of the application is displayed
- **THEN** the screen uses the native platform style (native menu bar, toolbar, buttons, tables, dialogs)

### Requirement: Menu bar with dropdown menus
The system SHALL show a native menu bar (QMenuBar) at the top of the main window with the menus File, CBS, and Help. Each menu opens as a dropdown list of actions: File offers New project and Quit; CBS offers CBS templates; Help offers About.

#### Scenario: Opening a menu
- **WHEN** the user activates a menu in the menu bar (e.g. CBS)
- **THEN** a dropdown with that menu's actions is shown

#### Scenario: Menu actions navigate
- **WHEN** the user picks "CBS templates" in the CBS menu or "New project" in the File menu
- **THEN** the application switches to the corresponding screen (CBS overview, project list)

#### Scenario: Quit and About
- **WHEN** the user picks Quit in the File menu
- **THEN** the application closes
- **WHEN** the user picks About in the Help menu
- **THEN** a dialog with application information is shown

### Requirement: Toolbar with the screen's primary actions
The system SHALL show a toolbar (QToolBar) directly below the menu bar, containing that screen's primary action buttons exactly once as QActions: Add project and CBS templates on the project list; Back, Add item, Delete on the project detail (Delete acts on the selected line-item row); New, Rename, Open, Delete on the CBS overview; Back, Add, Save, Up, Down, In, Out, Delete on the CBS editor.

#### Scenario: Toolbar on the project list
- **WHEN** the project list screen is displayed
- **THEN** the toolbar shows the buttons "Add project" and "CBS templates", each exactly once

#### Scenario: Toolbar on the CBS editor
- **WHEN** the entry view of a template is displayed
- **THEN** the toolbar shows Back, Add, Save, Up, Down, In, Out, Delete, each exactly once, and they act on the selected entry row
