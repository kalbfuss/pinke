# Spec Delta

## Purpose

Stores projects and their line items in a local SQLite database on the user's device so that estimates survive application restarts.

## ADDED Requirements

### Requirement: Persist changes immediately
The system SHALL write every project and line-item change (create, edit, delete) to the SQLite database at the time it happens.

#### Scenario: Creating a project and restarting
- **WHEN** the user creates a project and then quits and relaunches the application
- **THEN** the project is still present in the project list after relaunch

#### Scenario: Editing a line item and restarting
- **WHEN** the user edits a line item, quits, and relaunches the application
- **THEN** the edited values and the recomputed total are shown after relaunch

### Requirement: Load stored data on startup
The system SHALL read all projects and line items from the SQLite database when the application starts.

#### Scenario: Startup with existing data
- **WHEN** the application starts and the database contains projects
- **THEN** all stored projects and their line items are loaded and displayed

### Requirement: Store the database in the platform app-data location
The system SHALL place the SQLite database file in the application's per-user data directory of the host platform.

#### Scenario: Locating the database file
- **WHEN** the application has stored at least one project
- **THEN** a SQLite database file exists in the platform's per-user application data directory

### Requirement: Start with an empty database when none exists
The system SHALL create a fresh, empty database when no database file exists yet, instead of failing.

#### Scenario: First launch on a new device
- **WHEN** the application is started for the first time on a device
- **THEN** an empty database is created and the project list shows the empty state
