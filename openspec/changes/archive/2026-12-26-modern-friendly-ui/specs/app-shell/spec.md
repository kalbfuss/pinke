# Spec Delta

## ADDED Requirements

### Requirement: Modern, friendly appearance
The system SHALL render the application in a modern, friendly light theme: a defined color palette (background, surface, primary, accent, text, header colors), consistent padding and spacing, a colored app bar, and a light window background on every screen.

#### Scenario: Inspecting the chrome of any screen
- **WHEN** any screen of the application is displayed
- **THEN** the screen uses the shared palette (app bar, background, buttons) with consistent padding and spacing

### Requirement: Menu bar with dropdown menus
The system SHALL show a menu bar (app bar) at the top of every screen with the app name and the menus File, CBS, and Help. Each menu opens as a dropdown list of actions: File offers New project and Quit; CBS offers CBS templates; Help offers About.

#### Scenario: Opening a menu
- **WHEN** the user activates a menu in the app bar (e.g. CBS)
- **THEN** a dropdown with that menu's actions is shown

#### Scenario: Menu actions navigate
- **WHEN** the user picks "CBS templates" in the CBS menu or "New project" in the File menu
- **THEN** the application switches to the corresponding screen (CBS overview, project list)

#### Scenario: Quit and About
- **WHEN** the user picks Quit in the File menu
- **THEN** the application closes
- **WHEN** the user picks About in the Help menu
- **THEN** a popup with application information is shown

### Requirement: Toolbar with the screen's primary actions
The system SHALL show a toolbar directly below the menu bar on every screen, containing that screen's primary action buttons exactly once: Add project and CBS templates on the project list; Back and Add item on the project detail; New, Rename, Open, Delete on the CBS overview; Back, Add, Save, Up, Down, In, Out, Delete on the CBS editor.

#### Scenario: Toolbar on the project list
- **WHEN** the project list screen is displayed
- **THEN** the toolbar shows the buttons "Add project" and "CBS templates", each exactly once

#### Scenario: Toolbar on the CBS editor
- **WHEN** the entry view of a template is displayed
- **THEN** the toolbar shows Back, Add, Save, Up, Down, In, Out, Delete, each exactly once, and they act on the selected entry row
