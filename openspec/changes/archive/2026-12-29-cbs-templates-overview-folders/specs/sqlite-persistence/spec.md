# sqlite-persistence Delta

## ADDED Requirements

### Requirement: Template folders and descriptions are persisted
The database SHALL persist a `description`, an optional `folder_id`, and a manual-order `position` for every CBS template, and a `kind` ("project"/"template") for every folder, so template folders form their own hierarchy separate from project folders. Older databases SHALL be migrated additively on startup (missing columns added with defaults; existing rows get kind "project" and empty descriptions).

#### Scenario: Upgrading an older database
- **WHEN** the application opens a database created before template folders existed
- **THEN** the new columns exist with defaults (kind "project", empty description, NULL folder/position), all existing templates and folders are unchanged, and no data is lost

#### Scenario: Template folder hierarchy survives a restart
- **WHEN** the user organizes templates into folders, quits, and relaunches
- **THEN** the folders (kind "template") and the templates' folder assignments and positions are shown exactly as before
