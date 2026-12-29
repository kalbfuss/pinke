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
The system SHALL display each entry of a CBS template as a node of the entry tree (QTreeWidget), left-aligned, with child nodes indented one level deeper under their parent (native tree indentation, top-level entries at the left edge); the selected node is highlighted.

#### Scenario: Entry rows in the CBS entry view
- **WHEN** the entry tree of a CBS template is shown
- **THEN** every entry node's text starts at the left edge of its depth level in the tree

#### Scenario: Selected row highlighted
- **WHEN** an entry node is selected in the entry tree
- **THEN** the whole row of that node is highlighted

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

### Requirement: Expand and collapse the entry tree
Nodes of the entry tree that have children SHALL be expandable and collapsible (disclosure triangle); the expansion state SHALL be kept while the tab is open. The toolbar SHALL offer Expand all, Collapse all, and Expand to level… (a menu listing Level 1 up to the tree's maximum depth), expanding exactly the nodes above the chosen level. The actions SHALL respond immediately even for large templates (e.g. the built-in SIA BKP with hundreds of entries): the collapsible-node set SHALL be derived from a single entries query, not one query per entry.

#### Scenario: Collapsing and expanding a node
- **WHEN** the user clicks the disclosure triangle of a node with children
- **THEN** its child nodes are hidden (collapsed) or shown again (expanded)

#### Scenario: Expand all and collapse all
- **WHEN** the user activates Expand all or Collapse all in the entry editor toolbar
- **THEN** every node with children is expanded or collapsed

#### Scenario: Expand to level
- **WHEN** the user opens the Expand to level… menu of a tree with maximum depth 3 and chooses Level 2
- **THEN** all nodes above level 2 are expanded and nodes at level 2 and deeper are collapsed

#### Scenario: Collapse all responds immediately on a large template
- **WHEN** the entry tree of the built-in SIA BKP template (hundreds of entries) is fully expanded and the user activates Collapse all
- **THEN** every node with children collapses without a noticeable delay (the entries are read once, not once per entry)
