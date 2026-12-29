# cbs-template-management Delta

## ADDED Requirements

### Requirement: Show Created and Last modified in the template detail panel
The system SHALL show the read-only fields "Created" and "Last modified" in
the CBS template detail panel right of the template tree, formatted as date
and time of the active interface language's locale. In create mode (before
the template exists) both fields SHALL show a placeholder dash. The fields
SHALL NOT be editable.

#### Scenario: Timestamps of an existing template
- **WHEN** the user clicks a template node in the CBS overview tree
- **THEN** the detail panel shows the template's "Created" and "Last modified" timestamps, locale-formatted

#### Scenario: Create mode shows a placeholder
- **WHEN** the template detail panel is opened in create mode (Add template)
- **THEN** both timestamp fields show a dash and are not editable
