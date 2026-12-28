# Spec Delta

## ADDED Requirements

### Requirement: Unit-of-measure changes are undoable
The system SHALL record `create_unit`, `update_unit`, and `delete_unit` as
mutating storage methods, so adding, editing, or deleting a unit of measure
in the Preferences dialog can be undone and redone like other data changes.

#### Scenario: Undoing a unit deletion
- **WHEN** the user deletes a unit of measure and then undoes
- **THEN** the unit reappears in the units list with its code and label

#### Scenario: Undoing a unit edit
- **WHEN** the user edits a unit's label and then undoes
- **THEN** the previous label is restored
