# Spec Delta

## MODIFIED Requirements

### Requirement: Edit an existing line item
The system SHALL allow editing the description, quantity, unit price, and CBS code of an existing line item, subject to the same validity rules as adding. Editing SHALL happen in a modal dialog opened by double-clicking the line item's row in the project detail tab, prefilled with the item's current values.

#### Scenario: Editing a line item
- **WHEN** the user double-clicks a line-item row, changes its values to valid ones in the edit dialog, including a CBS code from the project's template, and confirms
- **THEN** the line item is updated and the project total reflects the new values

#### Scenario: Rejecting invalid edits
- **WHEN** the user confirms the edit dialog with an empty description, a quantity of zero or less, a negative unit price, or a CBS code outside the project's template
- **THEN** the line item is not changed and an error message is shown in the dialog
