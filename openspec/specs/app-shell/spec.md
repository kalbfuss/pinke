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
