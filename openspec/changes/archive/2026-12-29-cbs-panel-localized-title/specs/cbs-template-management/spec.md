# cbs-template-management Delta

## MODIFIED Requirements

### Requirement: Show entries in a tree with a detail panel
The system SHALL show the entries of a CBS template in a tree widget (QTreeWidget) with a header row and the columns Code and Description; each entry is a node, child entries are nested under their parent, and nodes with children can be expanded and collapsed. Clicking an entry node SHALL select it (highlighted) and open its detail panel right of the tree. The tree's column widths SHALL adapt to the content plus a spacing allowance to the neighboring columns. The detail panel SHALL contain the Code and Description inputs, the parent picker, and Save/Delete buttons, and SHALL show the entry's title in the active language (the same localized text as the tree's Description cell).

#### Scenario: Entry tree with header
- **WHEN** the entry view of a template is displayed
- **THEN** the entries are shown as a tree under a header row with the columns Code and Description, children nested under their parent

#### Scenario: Selecting an entry node
- **WHEN** the user clicks an entry node in the entry tree
- **THEN** the node is selected (highlighted) and its details appear in the detail panel right of the tree

#### Scenario: Columns are content-fitted
- **WHEN** the entry tree is displayed
- **THEN** each column is as wide as its content plus the spacing allowance to the neighboring columns

#### Scenario: Detail panel shows the localized title
- **WHEN** the UI language is English and a built-in BKP entry is selected
- **THEN** the detail panel's description field shows the English title (e.g. "Building"), the same text as the tree cell — not the stored German seed wording

## MODIFIED Requirements

### Requirement: Edit and remove entries
The system SHALL allow editing an entry's code, description, and parent selection-based: selecting an entry row opens a detail panel right of the entry tree showing the entry's code, description, and parent picker, and a Save button in the panel applies the panel to the selected entry (subject to the same code-uniqueness and parent rules); a Delete button removes the selected entry. Saving SHALL NOT overwrite the stored seed wording of a built-in entry with its translation when the localized title was left unchanged. Deleting an entry SHALL ask for confirmation first (Yes/Cancel dialog); only on Yes the entry is removed — when it has children, the dialog SHALL say that they become top-level entries. Removing an entry SHALL NOT change existing line items, which keep their stored code.

#### Scenario: Editing an entry
- **WHEN** the user changes an entry's description in the detail panel and activates Save
- **THEN** the entry shows the new description

#### Scenario: Editing an entry from the entry list
- **WHEN** the user selects an entry row, changes the code or description in the detail panel right of the tree, and activates Save
- **THEN** the entry is updated with the new values and shown in the tree

#### Scenario: Saving an unchanged localized title keeps the seed wording
- **WHEN** the UI language is English, a built-in BKP entry is selected, and the user activates Save without changing the localized title
- **THEN** the stored description remains the German seed wording (so the entry keeps translating), not the English text

#### Scenario: Removing an entry
- **WHEN** the user selects an entry, activates Delete, and confirms the confirmation dialog with Yes
- **THEN** the entry is removed from the template; line items that referenced its code keep their code

#### Scenario: Cancelling the deletion keeps the entry
- **WHEN** the user selects an entry, activates Delete, and cancels the confirmation dialog
- **THEN** nothing is deleted, the entry stays selected, and the detail panel stays open
