# project-management Delta

## ADDED Requirements

### Requirement: Change the project's CBS template only while it has no line items
The system SHALL allow switching a project's CBS template in the detail
panel only while the project has no line items. Once the project contains at
least one line item (whose CBS code belongs to the current template), saving
a different template SHALL be rejected with an error message in the panel,
and the project SHALL keep its current template. Saving with the unchanged
template SHALL stay allowed even when the project has line items.

#### Scenario: Switching the template of an empty project
- **WHEN** the user picks a different CBS template for a project without line items and activates Save
- **THEN** the project's template is changed and stored

#### Scenario: Switching the template of a project with line items is rejected
- **WHEN** the project has at least one line item, the user picks a different CBS template and activates Save
- **THEN** nothing is changed, the project keeps its template, and an error message is shown in the panel

#### Scenario: Saving with the unchanged template works with line items present
- **WHEN** the project has line items and the user activates Save without changing the template
- **THEN** the save succeeds and the template is unchanged
