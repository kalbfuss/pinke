# Spec Delta

## MODIFIED Requirements

### Requirement: List all projects
The system SHALL show every stored project in the project overview as a table widget (QTableWidget) with a header row and the columns Project, CBS, and Total, listing each project by name, with whole-row selection.

#### Scenario: Viewing the project list
- **WHEN** the project overview tab is displayed
- **THEN** every stored project is listed by name in the table under the headers Project, CBS, and Total

#### Scenario: Selecting a project row
- **WHEN** the user clicks a project's row in the overview table
- **THEN** the whole row is selected (highlighted) and the toolbar actions apply to it
