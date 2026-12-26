# Spec Delta

## MODIFIED Requirements

### Requirement: Edit and remove entries
The system SHALL allow editing an entry's code, description, and parent from the entry list — the edit action of an entry row loads its current values into the entry form, and saving stores them (subject to the same code-uniqueness and parent rules) — and removing an entry. Removing an entry SHALL NOT change existing line items, which keep their stored code.

#### Scenario: Editing an entry
- **WHEN** the user changes an entry's description and confirms
- **THEN** the entry shows the new description

#### Scenario: Editing an entry from the entry list
- **WHEN** the user activates the edit action of an entry row, changes the code or description in the form, and saves
- **THEN** the entry is updated with the new values and shown in the list

#### Scenario: Removing an entry
- **WHEN** the user deletes an entry
- **THEN** the entry is removed from the template; line items that referenced its code keep their code

## ADDED Requirements

### Requirement: Insert an entry at any hierarchy position
The system SHALL allow inserting a new entry at any position of the hierarchy: top level or under a chosen parent entry, where it appears at the end of its sibling group; the user can then reorder it with the move up/down actions.

#### Scenario: Inserting a child entry
- **WHEN** the user adds an entry and chooses a parent entry in the parent picker
- **THEN** the new entry is inserted as the last child of that parent

#### Scenario: Inserting a top-level entry and moving it
- **WHEN** the user adds an entry at top level and then moves it up/down
- **THEN** the entry appears at the chosen position among the top-level entries
