# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Remove a line item
The system SHALL ask for confirmation before removing a line item; only on
confirmation SHALL the line item be removed from the project.

#### Scenario: Deleting a line item
- **WHEN** the user deletes a line item and confirms the confirmation dialog
- **THEN** the line item is removed from the project and the project total is recomputed without it

#### Scenario: Cancelling the deletion
- **WHEN** the user deletes a line item and cancels the confirmation dialog
- **THEN** the line item is kept, the selection and the detail panel stay unchanged
