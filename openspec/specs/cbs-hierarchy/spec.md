# cbs-hierarchy Specification

## Purpose

Lets users organize the entries of a CBS template (Kostenstrukturplan) hierarchically: each entry may reference an optional parent entry of the same template, forming a tree that is listed in tree order and displayed indented and left-aligned.

## Requirements

### Requirement: Assign an optional parent entry to a CBS entry
The system SHALL allow each CBS entry to reference an optional parent entry of the same template; entries without a parent are top-level entries. A chosen parent SHALL exist and belong to the same template; a non-existent parent or a parent of another template SHALL be rejected with an error message.

#### Scenario: Adding a child entry
- **WHEN** the user adds an entry and picks an existing entry of the same template as its parent
- **THEN** the entry is stored with that parent and appears below the parent in the entry list

#### Scenario: Adding a top-level entry
- **WHEN** the user adds an entry without choosing a parent
- **THEN** the entry is stored as a top-level entry

#### Scenario: Rejecting a parent of another template
- **WHEN** the user attempts to set a parent that does not exist or belongs to a different template
- **THEN** the entry is not added (or not changed) and an error message is shown

### Requirement: Reject cyclic parent references
The system SHALL reject setting an entry's parent to the entry itself or to one of its descendants, so the entries always form a tree.

#### Scenario: Rejecting a direct self-reference
- **WHEN** the user sets an entry's parent to the entry itself
- **THEN** the change is rejected and an error message is shown

#### Scenario: Rejecting a cycle through descendants
- **WHEN** the user sets an entry's parent to one of its own descendants
- **THEN** the change is rejected and an error message is shown

### Requirement: Deleting a parent promotes its children to the top level
The system SHALL NOT delete the children of a deleted entry; they SHALL become top-level entries (their parent reference is cleared). Existing line items keep their stored CBS codes.

#### Scenario: Deleting a parent entry
- **WHEN** the user deletes an entry that has child entries
- **THEN** the children remain stored, now as top-level entries, and line items are unchanged

### Requirement: List entries in tree order
The system SHALL list a template's entries in tree order: each parent appears directly before its children, and siblings are ordered by their explicit position (changeable via the move up/down actions). Entries without a stored position (e.g. right after seeding or migration) are ordered by code, so existing plans keep their order.

#### Scenario: Viewing the entry list
- **WHEN** the entry list of a template is displayed
- **THEN** every parent appears directly before its children and siblings are ordered by their position

#### Scenario: Order of a freshly seeded template
- **WHEN** the entry list of a newly seeded BKP template is displayed
- **THEN** siblings are ordered by code (e.g. `21` before `22`), matching the code list

### Requirement: Show entry rows left-aligned and indented by depth
The system SHALL display each entry row of a CBS template in the table widget (QTableWidget) left-aligned, with the code cell shifted right according to the entry's depth in the hierarchy (top-level entries at the left edge); the selected row is highlighted.

#### Scenario: Entry rows in the CBS entry view
- **WHEN** the entry list of a CBS template is shown
- **THEN** every row's text starts at the left edge of its row, indented by its hierarchy depth

#### Scenario: Selected row highlighted
- **WHEN** an entry row is selected in the entry table
- **THEN** all cells of that row are highlighted

### Requirement: Choose the parent when adding an entry
The system SHALL offer a parent picker when adding an entry to a template, listing "top level" plus all existing entries of that template.

#### Scenario: Adding an entry with the parent picker
- **WHEN** the add-entry form of a template is shown
- **THEN** the user can choose "top level" or any existing entry of the template as the parent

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
