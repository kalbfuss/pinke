# Spec Delta

## Purpose

Lets users manage cost-estimation projects: creating, listing, opening, and deleting the projects whose costs the application estimates.

## ADDED Requirements

### Requirement: Create a project with a non-empty name
The system SHALL allow creating a new project and SHALL reject an empty name.

#### Scenario: Creating a project successfully
- **WHEN** the user enters a non-empty project name and confirms creation
- **THEN** the project is created, stored, and appears in the project list

#### Scenario: Rejecting an empty name
- **WHEN** the user attempts to create a project with an empty name
- **THEN** no project is created and an error message is shown

### Requirement: List all projects
The system SHALL show every stored project in the project list.

#### Scenario: Viewing the project list
- **WHEN** the project list view is displayed
- **THEN** every stored project is listed by name

### Requirement: Open a project
The system SHALL open the detail view of a selected project.

#### Scenario: Selecting a project
- **WHEN** the user selects a project from the list
- **THEN** the project detail view shows the project name and its line items

### Requirement: Delete a project with its line items
The system SHALL delete a project only after user confirmation, removing its line items as well.

#### Scenario: Confirming deletion
- **WHEN** the user confirms deletion of a project
- **THEN** the project and all of its line items are permanently removed and no longer listed

#### Scenario: Cancelling deletion
- **WHEN** the user cancels the deletion confirmation
- **THEN** the project and its line items remain unchanged
