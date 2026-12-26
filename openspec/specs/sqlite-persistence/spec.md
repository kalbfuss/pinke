# sqlite-persistence Specification

## Purpose

Stores projects and their line items in a local SQLite database on the user's device so that estimates survive application restarts.

## Requirements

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

### Requirement: Store CBS templates and their entries
The system SHALL store every CBS template (name, built-in flag) and every entry (template, code, description, optional parent entry reference, sibling position) in the SQLite database in the tables `cbs_templates` and `cbs_entries`, with entry codes unique per template, the parent reference in the nullable `cbs_entries.parent_id` column (NULL for top-level entries), and the sibling position in the nullable `cbs_entries.position` column (NULL = order by code), and SHALL reload them on startup.

#### Scenario: Template survives a restart
- **WHEN** the user creates a CBS template with entries, quits, and relaunches the application
- **THEN** the template and its entries are shown after relaunch

#### Scenario: Parent reference survives a restart
- **WHEN** the user adds a child entry under a parent entry, quits, and relaunches the application
- **THEN** the child entry is shown after relaunch below its parent

#### Scenario: Custom order survives a restart
- **WHEN** the user reorders entries, quits, and relaunches the application
- **THEN** the entries are shown after relaunch in the reordered sequence

### Requirement: Persist the project's CBS template and the line-item CBS codes
The system SHALL store each project's CBS template reference and each line item's CBS code in the SQLite database and SHALL reload them on startup.

#### Scenario: CBS code survives a restart
- **WHEN** the user adds a line item with a CBS code, quits, and relaunches the application
- **THEN** the line item is shown after relaunch with its CBS code

### Requirement: Seed the built-in SIA BKP template
The system SHALL insert the built-in SIA BKP template with its entries when the database has no built-in template yet.

#### Scenario: Opening a fresh database
- **WHEN** the application starts with a newly created database
- **THEN** the built-in SIA BKP template with its entries exists

### Requirement: Migrate databases created by older versions
The system SHALL add the new tables and columns to an existing database on startup without losing data — including the `cbs_entries.parent_id` and `cbs_entries.position` columns — assigning existing projects the built-in SIA BKP template and existing line items an empty CBS code. Existing entries without a position SHALL receive positions in their current tree order (by code), so their order does not change.

#### Scenario: Opening an old database
- **WHEN** the application starts with a database that has no CBS tables or columns but contains projects and line items
- **THEN** the projects and line items are preserved, projects get the SIA BKP template, and line items get an empty CBS code

#### Scenario: Opening a database from before the hierarchy change
- **WHEN** the application starts with a database whose `cbs_entries` table has no `parent_id` column
- **THEN** the column is added with existing entries as top-level, the built-in template gains the missing BKP entries with their parent links, and all existing data is preserved

#### Scenario: Opening a database from before the position column
- **WHEN** the application starts with a database whose `cbs_entries` table has no `position` column
- **THEN** the column is added, every existing entry gets a position in its current tree order, the built-in template gains the missing BKP entries with their parent links, and all existing data is preserved
