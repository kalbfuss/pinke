# cbs-template-management Delta

## MODIFIED Requirements

### Requirement: Edit and remove entries
The system SHALL allow editing an entry's code, description, and parent selection-based: selecting an entry row opens a detail panel right of the entry tree showing the entry's code, description, and parent picker, and a Save button in the panel applies the panel to the selected entry (subject to the same code-uniqueness and parent rules); a Delete button removes the selected entry. Removing an entry SHALL NOT change existing line items, which keep their stored code.

#### Scenario: Editing an entry
- **WHEN** the user changes an entry's description in the detail panel and activates Save
- **THEN** the entry shows the new description

#### Scenario: Editing an entry from the entry list
- **WHEN** the user selects an entry row, changes the code or description in the detail panel right of the tree, and activates Save
- **THEN** the entry is updated with the new values and shown in the tree

#### Scenario: Removing an entry
- **WHEN** the user selects an entry and activates Delete
- **THEN** the entry is removed from the template; line items that referenced its code keep their code

### Requirement: Insert an entry at any hierarchy position
The system SHALL allow inserting a new entry via a single Add action that opens the detail panel right of the tree in create mode, using its parent picker: top level or under a chosen parent entry, where it appears at the end of its sibling group; the user can then reorder it with the move up/down actions.

#### Scenario: Inserting a child entry
- **WHEN** the user fills the detail panel, chooses a parent entry in the parent picker, and activates Save
- **THEN** the new entry is inserted as the last child of that parent

#### Scenario: Inserting a top-level entry and moving it
- **WHEN** the user activates Save in the detail panel with the parent picker at "top level" and then moves the new entry up/down
- **THEN** the entry appears at the chosen position among the top-level entries

### Requirement: Each action button appears only once and applies to the selection
The system SHALL show every action exactly once per CBS view — New, Rename, Open, Delete in the template overview tab and Add, Up, Down, In, Out, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level… in a CBS editor tab — as icon actions with tooltips in the toolbar of the active tab, each applying to the currently selected entry; no per-row action buttons SHALL be shown. The details of the selected entry SHALL be displayed in the detail panel right of the entry tree. The former Back actions are removed because tab switching replaces them.

#### Scenario: Entry view buttons
- **WHEN** the entry view of a template is displayed in its tab
- **THEN** the actions Add, Up, Down, In, Out, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level… each appear exactly once as toolbar icons and act on the selected entry row

#### Scenario: Template overview buttons
- **WHEN** the template overview tab is displayed
- **THEN** the actions New, Rename, Open, Delete each appear exactly once as toolbar icons and act on the selected template row, and the name input for new/rename is part of this overview

#### Scenario: Details of the selected entry below the list
- **WHEN** the user selects an entry row in the entry view
- **THEN** the selected entry's code, description, and parent are shown in the detail panel right of the entry tree

## REMOVED Requirements

### Requirement: Show entries in a table

## ADDED Requirements

### Requirement: Show entries in a tree with a detail panel
The system SHALL show the entries of a CBS template in a tree widget (QTreeWidget) with a header row and the columns Code and Description; each entry is a node, child entries are nested under their parent, and nodes with children can be expanded and collapsed. Clicking an entry node SHALL select it (highlighted) and open its detail panel right of the tree. The tree's column widths SHALL adapt to the content plus a spacing allowance to the neighboring columns. The detail panel SHALL contain the Code and Description inputs, the parent picker, and Save/Delete buttons.

#### Scenario: Entry tree with header
- **WHEN** the entry view of a template is displayed
- **THEN** the entries are shown as a tree under a header row with the columns Code and Description, children nested under their parent

#### Scenario: Selecting an entry node
- **WHEN** the user clicks an entry node in the entry tree
- **THEN** the node is selected (highlighted) and its details appear in the detail panel right of the tree

#### Scenario: Columns are content-fitted
- **WHEN** the entry tree is displayed
- **THEN** each column is as wide as its content plus the spacing allowance to the neighboring columns

### Requirement: Clipboard operations on CBS entries
The system SHALL offer Copy, Cut, Paste, and Duplicate actions for the selected entry: Copy places the entry on the session clipboard, Cut places it as a move, Paste inserts the clipboard entry under the selected entry (or at top level when nothing is selected) — a cut moves the whole subtree and clears the clipboard, a copy deep-copies the subtree with fresh unique codes and keeps the clipboard — and Duplicate copies the entry into its own parent. Moving an entry into its own descendant SHALL be rejected with an error message; copied entries SHALL get unique codes within the template (e.g. "<code> (copy)").

#### Scenario: Duplicating an entry
- **WHEN** the user selects an entry with children and activates Duplicate
- **THEN** the whole subtree is copied into the same parent with fresh unique codes and the copy is selected

#### Scenario: Copy and paste under another entry
- **WHEN** the user copies an entry, selects another entry, and activates Paste
- **THEN** a deep copy of the subtree appears under the selected entry with unique codes, and the clipboard stays for further pastes

#### Scenario: Cut and paste moves the subtree
- **WHEN** the user cuts an entry, selects another entry, and activates Paste
- **THEN** the entry and its subtree move under the selected entry and the clipboard is cleared

#### Scenario: Pasting into its own descendant is rejected
- **WHEN** the user cuts an entry and pastes it under one of its own descendants
- **THEN** nothing is moved and an error message is shown
