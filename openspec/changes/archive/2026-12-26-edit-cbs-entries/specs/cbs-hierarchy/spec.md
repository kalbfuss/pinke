# Spec Delta

## MODIFIED Requirements

### Requirement: List entries in tree order
The system SHALL list a template's entries in tree order: each parent appears directly before its children, and siblings are ordered by their explicit position (changeable via the move up/down actions). Entries without a stored position (e.g. right after seeding or migration) are ordered by code, so existing plans keep their order.

#### Scenario: Viewing the entry list
- **WHEN** the entry list of a template is displayed
- **THEN** every parent appears directly before its children and siblings are ordered by their position

#### Scenario: Order of a freshly seeded template
- **WHEN** the entry list of a newly seeded BKP template is displayed
- **THEN** siblings are ordered by code (e.g. `21` before `22`), matching the code list

## ADDED Requirements

### Requirement: Move an entry up or down among its siblings
The system SHALL allow moving an entry one position up or down within its own sibling group (entries with the same parent); the new order SHALL be persisted. Moving the first entry up or the last entry down SHALL be a no-op.

#### Scenario: Moving an entry down
- **WHEN** the user moves an entry down
- **THEN** the entry swaps places with the next sibling and the new order is shown and persisted

#### Scenario: Moving at the edge is a no-op
- **WHEN** the user moves the first sibling up or the last sibling down
- **THEN** the order does not change

#### Scenario: Order survives a restart
- **WHEN** the user reorders entries, quits, and relaunches the application
- **THEN** the entries are shown in the reordered sequence

### Requirement: Indent an entry under its previous sibling
The system SHALL allow indenting an entry: it becomes the last child of its previous sibling (the sibling directly above it). Indenting the first sibling of a group SHALL be a no-op. The parent change SHALL pass the same validation as when adding (parent exists, same template, no cycle).

#### Scenario: Indenting an entry
- **WHEN** the user indents an entry that has a previous sibling
- **THEN** the entry becomes the last child of that sibling and is shown one level deeper

#### Scenario: Indenting the first sibling is a no-op
- **WHEN** the user indents the first entry of a sibling group
- **THEN** the hierarchy does not change

### Requirement: Outdent an entry to its parent's level
The system SHALL allow outdenting an entry: it becomes a sibling directly after its former parent (one level up). Outdenting a top-level entry SHALL be a no-op.

#### Scenario: Outdenting an entry
- **WHEN** the user outdents a child entry
- **THEN** the entry appears one level higher, directly after its former parent

#### Scenario: Outdenting a top-level entry is a no-op
- **WHEN** the user outdents a top-level entry
- **THEN** the hierarchy does not change
