# cbs-template-management Delta

## MODIFIED Requirements

### Requirement: Delete a CBS template
The system SHALL delete a user-created template via a single Delete action (toolbar or detail panel) that applies to the selected template, asking for confirmation first (Yes/Cancel dialog), and SHALL NOT allow deleting the built-in SIA BKP template. A template that any project still references SHALL NOT be deleted: the delete SHALL be rejected with an error message and the projects SHALL keep their template assignment (no silent repointing). Deleting an unreferenced template SHALL NOT delete or change projects or line items; existing line items keep their stored CBS code as plain text.

#### Scenario: Deleting a user-created template
- **WHEN** the user selects an unreferenced user-created template, activates Delete, and confirms the confirmation dialog with Yes
- **THEN** the template and its entries are removed; projects and line items remain unchanged

#### Scenario: Deleting a template referenced by a project is rejected
- **WHEN** the user selects a template that at least one project uses and activates Delete
- **THEN** nothing is deleted, the projects keep referencing the template, and an error message is shown

#### Scenario: Cancelling the deletion keeps the template
- **WHEN** the user selects a template, activates Delete, and cancels the confirmation dialog
- **THEN** nothing is deleted and the template stays

#### Scenario: Built-in template cannot be deleted
- **WHEN** the user selects the built-in SIA BKP template and activates Delete
- **THEN** the template is not deleted and an error message is shown
