# Spec Delta

## MODIFIED Requirements

### Requirement: Add a line item with valid values
The system SHALL add a line item only when it has a non-empty description, a quantity greater than zero, a unit price of zero or more, and a CBS code matching an entry of the project's CBS template. Line items are captured in a modal Add item dialog opened from the toolbar of the project detail tab; the former input row below the line-item table is removed.

#### Scenario: Adding a valid line item
- **WHEN** the user fills the Add item dialog with a description, a positive quantity, a unit price, and a CBS code from the project's template, then confirms
- **THEN** the line item is added to the project with that code and shown in the project's line-item table

#### Scenario: Rejecting invalid values
- **WHEN** the user confirms the Add item dialog with an empty description, a quantity of zero or less, a negative unit price, or no CBS code
- **THEN** the line item is not added and an error message is shown in the dialog

#### Scenario: Rejecting a CBS code outside the template
- **WHEN** the user confirms the Add item dialog with a CBS code that is not an entry of the project's template
- **THEN** the line item is not added and an error message is shown in the dialog
