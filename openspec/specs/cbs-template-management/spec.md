# cbs-template-management Specification

## Purpose

Lets users manage Cost Breakdown Structure templates (Kostenstrukturplan) separately from projects: multiple templates, each with entries that carry a code and an optional description.

## Requirements

### Requirement: Create a CBS template with a non-empty, unique name
The system SHALL allow creating a CBS template with a non-empty name that is unique among all templates, and SHALL reject empty or duplicate names.

#### Scenario: Creating a template
- **WHEN** the user enters a new, non-empty template name and confirms
- **THEN** the template is created, stored, and appears in the template list

#### Scenario: Rejecting an empty or duplicate name
- **WHEN** the user attempts to create a template with an empty name or a name that already exists
- **THEN** no template is created and an error message is shown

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

### Requirement: Delete a CBS template
The system SHALL delete a user-created template via a single Delete action (toolbar or detail panel) that applies to the selected template, asking for confirmation first (Yes/Cancel dialog), and SHALL NOT allow deleting the built-in SIA BKP template. A template that any project still references SHALL NOT be deleted: the delete SHALL be rejected with an error message and the projects SHALL keep their template assignment (no silent repointing). Deleting an unreferenced template SHALL NOT delete or change projects or line items; existing line items keep their stored CBS code as plain text.

#### Scenario: Deleting a user-created template
- **WHEN** the user selects an unreferenced user-created template, activates Delete, and confirms the confirmation dialog with Yes
- **THEN** the template and its entries are removed; projects and line items remain unchanged

#### Scenario: Deleting a template referenced by a project is rejected
- **WHEN** the user selects a template that at least one project uses and activates Delete
- **THEN** nothing is deleted, the projects keep referencing the template, and an error message is shown

#### Scenario: Cancelling the deletion keeps the template
- **WHEN** the user selects a template, activates Delete, and cancels the confirmation dialog
- **THEN** nothing is deleted and the template stays

#### Scenario: Built-in template cannot be deleted
- **WHEN** the user selects the built-in SIA BKP template and activates Delete
- **THEN** the template is not deleted and an error message is shown

### Requirement: Clipboard operations on templates and folders
The system SHALL offer Copy, Cut, Paste, and Duplicate for the selected template or folder in the CBS overview, like in the project overview: a copy deep-copies the element into the target folder (a template copy includes all its entries and gets a unique name "<name> (copy)"/"(copy n)"; a folder copy includes its subfolders and contained templates), a cut moves it and clears the clipboard, Paste inserts into the selected folder (or top level), and Duplicate copies into the same parent. Moving a folder into its own descendant SHALL be rejected with an error message.

#### Scenario: Duplicating a template
- **WHEN** the user selects a template and activates Duplicate
- **THEN** a deep copy with all entries and a unique name appears in the same folder and is selected

#### Scenario: Cut and paste moves a template into a folder
- **WHEN** the user cuts a template, selects a folder, and activates Paste
- **THEN** the template moves into that folder and the clipboard is cleared

### Requirement: Show Created and Last modified in the template detail panel
The system SHALL show the read-only fields "Created" and "Last modified" in
the CBS template detail panel right of the template tree, formatted as date
and time of the active interface language's locale. In create mode (before
the template exists) both fields SHALL show a placeholder dash. The fields
SHALL NOT be editable.

#### Scenario: Timestamps of an existing template
- **WHEN** the user clicks a template node in the CBS overview tree
- **THEN** the detail panel shows the template's "Created" and "Last modified" timestamps, locale-formatted

#### Scenario: Create mode shows a placeholder
- **WHEN** the template detail panel is opened in create mode (Add template)
- **THEN** both timestamp fields show a dash and are not editable

### Requirement: Add an entry with a code and an optional description
The system SHALL allow adding an entry to a template with a code that is unique within that template and an optional description.

#### Scenario: Adding an entry with a description
- **WHEN** the user adds an entry with a code not yet used in the template and a description
- **THEN** the entry is stored with its code and description and shown in the template's entry list

#### Scenario: Adding an entry without a description
- **WHEN** the user adds an entry with a code and leaves the description empty
- **THEN** the entry is stored with an empty description

#### Scenario: Rejecting a duplicate code within the template
- **WHEN** the user adds an entry whose code already exists in the same template
- **THEN** the entry is not added and an error message is shown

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

### Requirement: Insert an entry at any hierarchy position
The system SHALL allow inserting a new entry via a single Add action that opens the detail panel right of the tree in create mode, using its parent picker: top level or under a chosen parent entry, where it appears at the end of its sibling group; the user can then reorder it with the move up/down actions.

#### Scenario: Inserting a child entry
- **WHEN** the user fills the detail panel, chooses a parent entry in the parent picker, and activates Save
- **THEN** the new entry is inserted as the last child of that parent

#### Scenario: Inserting a top-level entry and moving it
- **WHEN** the user activates Save in the detail panel with the parent picker at "top level" and then moves the new entry up/down
- **THEN** the entry appears at the chosen position among the top-level entries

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

### Requirement: Clipboard operations on CBS entries
The system SHALL offer Copy, Cut, Paste, and Duplicate actions for the selected entry: Copy places the entry on the session clipboard, Cut places it as a move, Paste inserts the clipboard entry under the selected entry (or at top level when nothing is selected) — a cut moves the whole subtree and clears the clipboard, a copy deep-copies the subtree with fresh unique codes and keeps the clipboard — and Duplicate copies the entry into its own parent. Moving an entry into its own descendant SHALL be rejected with an error message; copied entries SHALL get unique codes within the template (e.g. "<code> (copy)"). These operations SHALL respond immediately even for large subtrees (hundreds of entries): the storage SHALL not reload or flush row-by-row (no per-row session lookup, one flush per batch).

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

#### Scenario: Duplicating a large subtree responds immediately
- **WHEN** the user selects an entry whose subtree has hundreds of entries (e.g. a chapter of the built-in SIA BKP) and activates Duplicate
- **THEN** the whole subtree is copied without a noticeable delay

### Requirement: Import the bundled examples on first start
The system SHALL ship the built-in CBS templates as `.pinke` template containers in `<workspace>/examples/cbs templates/` and example projects as `.pinke` project containers in `<workspace>/examples/projects/`. When the application starts with an empty database (no projects, no templates, and no folders), the system SHALL first import every template container from `cbs templates/` into a template folder named "Examples" in the CBS overview, then import every project container from `projects/` into a project folder named "Examples" in the project overview (templates first, so project packages resolve the built-in template UUID). Within each subfolder the containers SHALL be imported sorted by filename; containers of the other kind SHALL be skipped. On later starts (non-empty database) or when a subfolder is missing, the system SHALL NOT import anything from it. Currently `cbs templates/` contains only the SIA BKP (`SIA-BKP.pinke`); `projects/` contains three BKP-based example projects (office building and production building with phases, subprojects, and allocations, production cell in an existing building).

#### Scenario: First launch on an empty database
- **WHEN** the application starts with a fresh, empty database and the examples subfolders exist
- **THEN** the template folder "Examples" contains the SIA BKP template, marked as built-in with the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5` and the full BKP hierarchy (e.g. chapter `2` with group `21`, trade `211`, and sub-position `211.0` linked as parent and child), and the project folder "Examples" contains the example projects, each referencing the built-in SIA BKP template

#### Scenario: Office building example shows phases and subprojects
- **WHEN** the application starts with a fresh, empty database and the examples subfolders exist
- **THEN** the imported office building example project contains the phases "Planung" and "Ausführung", the subprojects "Grundausbau", "Büros", "Kantine", and "Auditorium", and line items whose quantities are allocated across phase/subproject combinations, each allocation naming both a phase and a subproject, with the "Planung" phase carrying only indirect costs

#### Scenario: Production building example shows phases and subprojects
- **WHEN** the application starts with a fresh, empty database and the examples subfolders exist
- **THEN** the imported production building example project contains the phases "Planung", "Überbrückung", and "Ausführung", the subprojects "Grundausbau", "Synthese", "Aufreinigung", and "Isolation", and line items whose quantities are allocated across phase/subproject combinations, each allocation naming both a phase and a subproject, with the fee items split across all three phases and the "Planung" and "Überbrückung" phases carrying only indirect costs

#### Scenario: Example line items reference lowest-level CBS entries
- **WHEN** the bundled example projects are imported into an empty database
- **THEN** every line item's CBS code resolves to an existing entry of the referenced template that has no child entries, so no example row carries the legacy warning ("CBS code is not a lowest-level entry")

#### Scenario: Second start does not re-import
- **WHEN** the application starts again on the now non-empty database
- **THEN** no additional folder, template, or project is created and the existing "Examples" folders and their contents are unchanged

#### Scenario: Missing examples subfolder
- **WHEN** the application starts with an empty database but `examples/cbs templates/` or `examples/projects/` does not exist
- **THEN** nothing is imported from the missing subfolder; the other subfolder is still imported and the database is no longer empty

### Requirement: Open a CBS template by double-click
The system SHALL open the entry editor of a CBS template in its own tab when the user double-clicks the template's node in the CBS overview tree, focusing the existing tab if that template is already open.

#### Scenario: Double-clicking a template node
- **WHEN** the user double-clicks a template node in the CBS overview tree
- **THEN** the template's entry editor is shown in its own tab (or the existing tab is focused)

### Requirement: Assign an immutable UUIDv4 to each user CBS template
The system SHALL assign every user-created CBS template a randomly generated canonical UUID version 4 string at creation. After initial assignment, application operations SHALL NOT change the template's UUID. Every existing user template without a UUID SHALL receive a random UUIDv4 during startup migration.

#### Scenario: Creating a user template
- **WHEN** a user or storage operation creates a CBS template
- **THEN** the template has a valid random UUIDv4 distinct from every other template UUID

#### Scenario: Renaming and reopening a user template
- **WHEN** the user template is renamed or the application restarts
- **THEN** the template keeps exactly the same UUID

#### Scenario: Migrating an existing user template
- **WHEN** startup opens a database whose user template row has no UUID
- **THEN** the row receives a random UUIDv4 once and keeps it on subsequent startups

### Requirement: Use a fixed UUIDv4 for the built-in SIA BKP template
The system SHALL assign the application-provided SIA BKP template the fixed canonical UUID version 4 string `437799a5-4f6b-4692-8bac-90b16c5961e5`, represented by the documented constant `BUILTIN_SIA_BKP_UUID`, in every database. The system SHALL NOT generate a database-local random UUID for this built-in template or change its UUID during renaming, restart, example import, or snapshot restore. At most one built-in CBS template SHALL exist.

#### Scenario: Creating the built-in template in independent databases
- **WHEN** two independent fresh databases each import the built-in SIA BKP example
- **THEN** both templates have exactly the UUID `437799a5-4f6b-4692-8bac-90b16c5961e5`

#### Scenario: Renaming, restarting, and re-importing the built-in template
- **WHEN** the built-in template is renamed, the application restarts, or its example archive is imported again
- **THEN** the template keeps exactly the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5`

#### Scenario: Migrating an existing built-in template without a UUID
- **WHEN** startup opens a database whose built-in SIA BKP row has no UUID
- **THEN** the row receives the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5` once and keeps it on subsequent startups

#### Scenario: Rejecting a conflicting built-in UUID
- **WHEN** a built-in SIA BKP row has a nonempty UUID different from `437799a5-4f6b-4692-8bac-90b16c5961e5`
- **THEN** startup fails loudly and leaves the conflicting identity unchanged instead of regenerating or silently replacing it

#### Scenario: Rejecting duplicate built-in templates
- **WHEN** persistence contains or is asked to store more than one built-in CBS template
- **THEN** the conflict is rejected loudly rather than silently merging, deleting, or replacing either template

### Requirement: Assign a type to a CBS entry
The system SHALL allow each CBS entry to have an optional type of `direct`, `indirect`, or `reserves`, edited in the existing entry detail panel and displayed with the localized labels `Direkt`, `Indirekt`, and `Reserven`. Custom and legacy entries SHALL remain unassigned until the user selects a type.

#### Scenario: Assigning and changing a type
- **WHEN** the user selects a CBS entry, chooses `Indirekt` in the detail panel, and saves
- **THEN** the entry retains the `indirect` type and displays `Indirekt` after reopening

#### Scenario: Leaving a custom entry unassigned
- **WHEN** the user creates or edits a custom entry without choosing a type
- **THEN** the entry is saved with no type and no type label is shown

### Requirement: Seed types in the built-in SIA BKP template
The built-in example archive `examples/cbs templates/SIA-BKP.pinke` SHALL be the single source of the SIA BKP data: codes, official German titles, parent links, positions, and entry types following the documented BKP chapter and second-level group mapping, with group 58 and all its descendants assigned to `reserves`. Installing the example on an empty database assigns every seed entry its type; startup does not modify seed types of an existing database.

#### Scenario: Fresh built-in template
- **WHEN** the built-in SIA BKP example is imported into an empty database
- **THEN** every seed entry has its mapped type, including direct building work, indirect fees and reserves group 58

#### Scenario: Representative group assignments
- **WHEN** the built-in seed is inspected
- **THEN** physical construction groups are direct, honorar and administrative groups are indirect, site overhead groups 12 and 13 are indirect, external infrastructure groups 05 and 06 are direct, and group 58 is reserves
