# Spec Delta

## ADDED Requirements

### Requirement: Store additional project data
The system SHALL store each project's sponsor, project manager, location,
and short description in the SQLite database and SHALL reload them on
startup. Databases created by older versions SHALL gain the new columns on
open with empty values, without altering or losing existing data.

#### Scenario: Additional data survives a restart
- **WHEN** the user edits a project's sponsor, project manager, location, and short description, quits, and relaunches the application
- **THEN** the stored values are shown again in the project's detail panel

#### Scenario: Opening a database from before the additional fields
- **WHEN** the application opens a database whose `projects` table has no sponsor, project manager, location, or short description columns
- **THEN** the columns are added with empty values and all previously stored projects and line items are preserved
