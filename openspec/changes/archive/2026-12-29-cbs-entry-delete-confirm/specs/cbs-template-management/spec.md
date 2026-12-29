# cbs-template-management Delta

## MODIFIED Requirements

### Requirement: Edit and remove entries
The system SHALL allow editing an entry's code, description, and parent selection-based: selecting an entry row opens a detail panel right of the entry tree showing the entry's code, description, and parent picker, and a Save button in the panel applies the panel to the selected entry (subject to the same code-uniqueness and parent rules); a Delete button removes the selected entry. Deleting an entry SHALL ask for confirmation first (Yes/Cancel dialog); only on Yes the entry is removed — when it has children, the dialog SHALL say that they become top-level entries. Removing an entry SHALL NOT change existing line items, which keep their stored code.

#### Scenario: Editing an entry
- **WHEN** the user changes an entry's description in the detail panel and activates Save
- **THEN** the entry shows the new description

#### Scenario: Editing an entry from the entry list
- **WHEN** the user selects an entry row, changes the code or description in the detail panel right of the tree, and activates Save
- **THEN** the entry is updated with the new values and shown in the tree

#### Scenario: Removing an entry
- **WHEN** the user selects an entry, activates Delete, and confirms the confirmation dialog with Yes
- **THEN** the entry is removed from the template; line items that referenced its code keep their code

#### Scenario: Cancelling the deletion keeps the entry
- **WHEN** the user selects an entry, activates Delete, and cancels the confirmation dialog
- **THEN** nothing is deleted, the entry stays selected, and the detail panel stays open
