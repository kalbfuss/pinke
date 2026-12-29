# cbs-template-management Delta

## MODIFIED Requirements

### Requirement: List all CBS templates in a folder tree
The system SHALL show every stored CBS template in the CBS management view as a tree widget (QTreeWidget) with a header row and the columns Template and Description; templates can be organized in folders (folder nodes with subfolders and templates nested, expandable/collapsible, like the project overview), and the tree's column widths SHALL adapt to the content plus a spacing allowance. Clicking a template or folder node SHALL select it (highlighted) and open its detail panel right of the tree; double-clicking a template SHALL open its entry editor in its own tab.

#### Scenario: Viewing the template tree
- **WHEN** the CBS management view is displayed
- **THEN** every stored template is listed by name in the tree under the columns Template and Description, grouped into folders when folders exist

#### Scenario: Selecting a template node
- **WHEN** the user clicks a template node in the tree
- **THEN** the node is selected (highlighted), its detail panel opens right of the tree showing name and description, and the toolbar actions apply to it

#### Scenario: Description column
- **WHEN** the CBS management view is displayed
- **THEN** the tree shows the columns Template and Description (no "Kind" column); the built-in template shows its seeded description

### Requirement: Organize templates in folders like projects
The system SHALL let the user organize CBS templates in folders exactly like projects in the project overview: folders can be nested, templates and folders can be moved by drag'n'drop (within the tree and into folders), the toolbar offers New folder plus Copy/Cut/Paste/Duplicate and Expand all/Collapse all/Expand to level…, and deleting a folder moves its contained templates to the parent folder. Template folders SHALL be a separate hierarchy from project folders (a folder belongs to either projects or templates).

#### Scenario: Creating a folder and moving a template into it
- **WHEN** the user creates a folder via New folder and drags a template onto it (or pastes it there)
- **THEN** the template appears nested under that folder in the CBS overview tree

#### Scenario: Deleting a folder keeps the templates
- **WHEN** the user deletes a template folder after confirmation
- **THEN** the folder and its subfolders are removed and the contained templates move to the parent folder (top level when none)

### Requirement: Edit a template in the detail panel
The system SHALL allow editing a template's name and description in the detail panel right of the tree: clicking a template node opens the panel with the template's name and description, and Save applies them (subject to the same non-empty, unique name rule as creation). The panel SHALL offer a Delete button that removes a user template after confirmation; the built-in template SHALL NOT be deletable.

#### Scenario: Renaming a template via the detail panel
- **WHEN** the user selects a template, changes the name in the detail panel, and activates Save
- **THEN** the template is renamed and the new name is shown in the tree

#### Scenario: Rename without a selection
- **WHEN** the user activates the Delete or rename actions without a selected node
- **THEN** nothing is changed and an error message is shown

### Requirement: Clipboard operations on templates and folders
The system SHALL offer Copy, Cut, Paste, and Duplicate for the selected template or folder in the CBS overview, like in the project overview: a copy deep-copies the element into the target folder (a template copy includes all its entries and gets a unique name "<name> (copy)"/"(copy n)"; a folder copy includes its subfolders and contained templates), a cut moves it and clears the clipboard, Paste inserts into the selected folder (or top level), and Duplicate copies into the same parent. Moving a folder into its own descendant SHALL be rejected with an error message.

#### Scenario: Duplicating a template
- **WHEN** the user selects a template and activates Duplicate
- **THEN** a deep copy with all entries and a unique name appears in the same folder and is selected

#### Scenario: Cut and paste moves a template into a folder
- **WHEN** the user cuts a template, selects a folder, and activates Paste
- **THEN** the template moves into that folder and the clipboard is cleared

### Requirement: Each action button appears only once and applies to the selection
The system SHALL show every action exactly once per CBS view — Add template, New folder, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level… in the template overview tab and Add, Up, Down, In, Out, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level… in a CBS editor tab — as icon actions with tooltips in the toolbar of the active tab, each applying to the currently selected node; no per-row action buttons SHALL be shown. The details of the selected node SHALL be displayed in the detail panel right of the tree. The former Back actions are removed because tab switching replaces them.

#### Scenario: Entry view buttons
- **WHEN** the entry view of a template is displayed in its tab
- **THEN** the actions Add, Up, Down, In, Out, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level… each appear exactly once as toolbar icons and act on the selected entry row

#### Scenario: Template overview buttons
- **WHEN** the template overview tab is displayed
- **THEN** the actions Add template, New folder, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level… each appear exactly once as toolbar icons and act on the selected node, and the detail panel right of the tree is part of this overview

#### Scenario: Details of the selected entry below the list
- **WHEN** the user selects an entry row in the entry view
- **THEN** the selected entry's code, description, and parent are shown in the detail panel right of the entry tree
