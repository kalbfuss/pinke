# Spec Delta

## ADDED Requirements

### Requirement: Store CBS templates and their entries
The system SHALL store every CBS template (name, built-in flag) and every entry (template, code, description) in the SQLite database in the tables `cbs_templates` and `cbs_entries`, with entry codes unique per template, and SHALL reload them on startup.

#### Scenario: Template survives a restart
- **WHEN** the user creates a CBS template with entries, quits, and relaunches the application
- **THEN** the template and its entries are shown after relaunch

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
The system SHALL add the new tables and columns to an existing database on startup without losing data, assigning existing projects the built-in SIA BKP template and existing line items an empty CBS code.

#### Scenario: Opening an old database
- **WHEN** the application starts with a database that has no CBS tables or columns but contains projects and line items
- **THEN** the projects and line items are preserved, projects get the SIA BKP template, and line items get an empty CBS code
