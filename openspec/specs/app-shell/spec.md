# app-shell Specification

## Purpose

Provides the graphical application shell that users launch on desktop or mobile devices, presenting an English-language interface and navigation between the project list and project detail views.

## Requirements

### Requirement: Application starts on the project list
The system SHALL open directly into the project list view when launched.

#### Scenario: First launch with no projects
- **WHEN** the application is started and no projects exist yet
- **THEN** the project list is shown with an empty-state message indicating that no projects exist

#### Scenario: Launch with existing projects
- **WHEN** the application is started and projects have been created before
- **THEN** the project list shows all stored projects

### Requirement: English user interface
The system SHALL display all user-visible labels, buttons, and messages in English.

#### Scenario: Inspecting visible text
- **WHEN** any screen of the application is displayed
- **THEN** every visible label, button, and message is in English

### Requirement: Navigation between project list and project detail
The system SHALL navigate from the project list to a project's detail view and back.

#### Scenario: Opening a project
- **WHEN** the user selects a project in the project list
- **THEN** the detail view for that project is shown

#### Scenario: Returning to the list
- **WHEN** the user activates the back action in a project detail view
- **THEN** the project list is shown again

### Requirement: Consistent behavior across platforms
The system SHALL provide the same core behavior on Windows, macOS, Linux, Android, and iOS.

#### Scenario: Using the app on any supported platform
- **WHEN** the application runs on Windows, macOS, Linux, Android, or iOS
- **THEN** launching, project list, navigation, and totals behave identically on all platforms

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
