# project-management Delta

## ADDED Requirements

### Requirement: Distinguish entry kinds by icons in the overview tree
The system SHALL show a kind icon in front of the name in the Name column of
every row of the project overview tree: a folder icon for folder rows and a
document icon for project rows, so users can tell the two entry kinds apart
at a glance. The icons SHALL be the platform's native standard icons.

#### Scenario: Viewing folder rows
- **WHEN** the project overview tree is displayed with at least one folder
- **THEN** every folder row shows a folder icon in front of its name

#### Scenario: Viewing project rows
- **WHEN** the project overview tree is displayed with at least one project
- **THEN** every project row shows a document icon in front of its name,
  visually distinct from the folder icon
