# project-management Delta

## ADDED Requirements

### Requirement: Show Created and Last modified in the project detail panel
The system SHALL show the read-only fields "Created" and "Last modified" in
the project detail panel right of the overview tree, formatted as date and
time of the active interface language's locale. In create mode (before the
project exists) both fields SHALL show a placeholder dash. The fields SHALL
NOT be editable.

#### Scenario: Timestamps of an existing project
- **WHEN** the user clicks a project row in the overview tree
- **THEN** the detail panel shows the project's "Created" and "Last modified" timestamps, locale-formatted

#### Scenario: Create mode shows a placeholder
- **WHEN** the detail panel is opened in create mode (Add project)
- **THEN** both timestamp fields show a dash and are not editable
