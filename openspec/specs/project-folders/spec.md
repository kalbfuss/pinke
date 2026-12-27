# project-folders Specification

## Purpose

Lets users group projects in hierarchical folders: a folder contains projects
and further folders, folder properties (name, short description) are editable
in a detail panel analogous to the project panel, folder contents expand and
collapse, and Copy/Cut/Paste/Duplicate toolbar actions move or deep-copy
folders and projects.

## Requirements

### Requirement: Group projects in hierarchical folders
The system SHALL let users create folders that form a hierarchy: a folder
SHALL contain projects and further folders, and a project SHALL belong to
exactly one folder or to the top level. Each folder SHALL store a non-empty
name and an optional short description.

#### Scenario: Creating a folder
- **WHEN** the user activates New folder, enters a non-empty name, and activates Save
- **THEN** the folder is stored inside the selected folder (or at the top level when no folder is selected) and appears in the overview tree

#### Scenario: Rejecting an empty folder name
- **WHEN** the user activates Save in the folder panel with an empty name
- **THEN** no folder is created and an error message is shown in the panel

#### Scenario: Nested folders
- **WHEN** the user creates a folder while another folder is selected
- **THEN** the new folder appears as a child of the selected folder in the tree

### Requirement: Edit folder properties in a detail panel
The system SHALL show an editable folder detail panel right of the overview
tree when the user clicks a folder row, displaying the folder's name and
short description in editable fields. The panel SHALL offer Save and Delete
buttons and a close symbol in its top-right corner, analogously to the
project detail panel, and only one of the two panels SHALL be visible at a
time.

#### Scenario: Clicking a folder row
- **WHEN** the user clicks a folder's row in the overview tree
- **THEN** the folder detail panel shows that folder's name and short description in editable fields

#### Scenario: Saving edited folder properties
- **WHEN** the user changes the folder's fields and activates Save
- **THEN** the changed data is stored and shown again when the folder is clicked later

### Requirement: Show and hide folder contents
The system SHALL let users expand and collapse a folder's contents in the
overview tree, both via the native disclosure triangles and via Expand-all
and Collapse-all toolbar buttons, and SHALL keep the expansion state across
refreshes within the session.

#### Scenario: Collapsing a folder
- **WHEN** the user collapses a folder
- **THEN** its child folders and projects are hidden until it is expanded again

#### Scenario: Expansion survives a refresh
- **WHEN** the user collapses a folder and a refresh rebuilds the tree (e.g. after saving a project)
- **THEN** the folder remains collapsed

### Requirement: Copy, cut, paste, and duplicate folders and projects
The system SHALL provide Copy, Cut, Paste, and Duplicate toolbar actions
for the selected folder or project. Copy and Cut SHALL place the selection
on a session clipboard; Paste SHALL insert the clipboard content into the
selected folder (the selected project's folder when a project is selected,
the top level when nothing is selected). Cut SHALL move the element, Copy
SHALL deep-copy it, and Duplicate SHALL copy it into its own parent. All
operations SHALL be undoable.

#### Scenario: Copying a project into a folder
- **WHEN** the user selects a project, activates Copy, selects a folder, and activates Paste
- **THEN** a copy of the project with all its line items appears in that folder and the original remains unchanged

#### Scenario: Cutting a folder into another folder
- **WHEN** the user selects a folder, activates Cut, selects another folder, and activates Paste
- **THEN** the folder (with its contents) is moved into the target folder and the clipboard is cleared

#### Scenario: Duplicating a project
- **WHEN** the user selects a project and activates Duplicate
- **THEN** a copy of the project with all its line items appears next to the original in the same folder

#### Scenario: Pasting without clipboard content
- **WHEN** the user activates Paste with an empty clipboard
- **THEN** nothing changes and a hint is shown

#### Scenario: Moving a folder into its own descendant
- **WHEN** the user cuts a folder and pastes it into one of its own subfolders
- **THEN** the move is rejected with an error message and nothing changes

### Requirement: Delete a folder with its subfolders
The system SHALL delete a folder only after user confirmation, removing its
subfolders recursively; the projects contained in the deleted folders SHALL
move to the deleted folder's parent (or the top level) instead of being
deleted.

#### Scenario: Confirming folder deletion
- **WHEN** the user selects a folder, activates Delete, and confirms
- **THEN** the folder and its subfolders are removed and their projects appear in the parent folder

#### Scenario: Cancelling folder deletion
- **WHEN** the user cancels the deletion confirmation
- **THEN** the folder and its contents remain unchanged

### Requirement: Persist the folder description field height
The system SHALL edit the folder's short description in a multi-line text
field whose height the user can adjust by dragging the handle at the
field's bottom edge, and SHALL persist an adjusted height so the field
reopens at that height after a restart — analogously to the project
detail panel's description field.

#### Scenario: Adjusting the folder description height
- **WHEN** the user drags the folder description field's bottom edge to a new height, quits, and relaunches the application
- **THEN** the folder description field reopens at the adjusted height

#### Scenario: Dragging resizes gradually in both directions
- **WHEN** the user drags the handle down or up
- **THEN** the field grows or shrinks gradually and no panel content collapses or disappears

### Requirement: Reorder folders and projects by drag and drop
The system SHALL let users rearrange folders and projects in the overview
tree by drag'n'drop and SHALL persist the manual order across restarts.
Every move SHALL be undoable, invalid targets SHALL be rejected without
changes, and a successful drop SHALL clear any active header-click sort.

#### Scenario: Reordering projects within a folder
- **WHEN** the user drags a project above another project of the same folder and drops it there
- **THEN** the project takes that position in the manual order and the new order survives a restart

#### Scenario: Moving a project into a folder by dropping onto it
- **WHEN** the user drags a project onto a folder row and drops it there
- **THEN** the project moves into that folder, appended at the end of its project group

#### Scenario: Moving a folder into another folder
- **WHEN** the user drags a folder onto another folder row and drops it there
- **THEN** the folder becomes a child of the target folder with its contents

#### Scenario: Rejecting a folder dropped into its own descendant
- **WHEN** the user drags a folder over one of its own subfolders
- **THEN** the drag shows a forbidden cursor, the drop is not accepted, and nothing changes

#### Scenario: Undoing a drag-and-drop move
- **WHEN** the user undoes after a drag-and-drop reorder or move
- **THEN** the previous order and hierarchy are restored

### Requirement: Show a folder picker in the project detail panel
The system SHALL show a folder picker in the project detail panel, directly
below the name field, as an alternative to assigning folders by drag'n'drop.
The picker SHALL list the top level (no folder) and every folder in
hierarchical order, indented by depth.

#### Scenario: Picker entries
- **WHEN** the user opens the project detail panel
- **THEN** the folder picker lists the top-level entry and all folders, indented by their depth in the hierarchy

#### Scenario: Preselection matches the context
- **WHEN** the user opens the project panel for an existing project or from a selected folder
- **THEN** the folder picker preselects the project's current folder or the selected folder respectively

### Requirement: Apply the picked folder on save
Saving the project panel SHALL store the picked folder: a new project is
created inside it, and an edited project is moved into it (appended at the
end of its project group) when the picked folder differs from its current
one. The move SHALL be undoable.

#### Scenario: Picking a folder for a new project
- **WHEN** the user opens the project panel in create mode, picks a folder in the folder picker, and activates Save
- **THEN** the new project is created inside the picked folder

#### Scenario: Creating a project at the top level
- **WHEN** the user picks the top-level entry (no folder) in the folder picker and activates Save
- **THEN** the new project is created at the top level of the overview tree

#### Scenario: Moving a project by saving a different folder
- **WHEN** the user picks a different folder in the project panel of an existing project and activates Save
- **THEN** the project moves into the picked folder, appended at the end of its project group

#### Scenario: Undoing a folder change from the panel
- **WHEN** the user undoes after saving a different folder in the project panel
- **THEN** the project returns to its previous folder

### Requirement: Expand and collapse a single folder
The project overview tree SHALL offer Expand and Collapse toolbar actions
that expand or collapse only the selected folder. A selected project row or
an empty selection leaves the tree unchanged.

#### Scenario: Expand the selected folder
- **WHEN** the user selects a collapsed folder row and triggers Expand
- **THEN** only that folder's contents become visible and all other nodes keep their expansion state

#### Scenario: Collapse the selected folder
- **WHEN** the user selects an expanded folder row and triggers Collapse
- **THEN** only that folder's contents are hidden and the folder row stays visible

#### Scenario: No expandable selection
- **WHEN** a project row is selected or no row is selected and the user triggers Expand or Collapse
- **THEN** the tree does not change

### Requirement: Expand the folder hierarchy to a chosen level
The project overview tree SHALL offer an Expand-to-level toolbar action
that asks for a 1-based level (top-level rows are level 1) and then shows
exactly the folder and project rows up to that level, keeping the
expansion state for the session.

#### Scenario: Show the first two levels
- **WHEN** the user chooses level 2
- **THEN** all folder and project rows up to level 2 are visible and deeper folders are collapsed

#### Scenario: Show only the top level
- **WHEN** the user chooses level 1
- **THEN** only the top-level folder and project rows are visible

#### Scenario: Choose a level beyond the tree depth
- **WHEN** the user chooses a level deeper than the deepest folder
- **THEN** all folders are expanded

#### Scenario: Cancel the level picker
- **WHEN** the user cancels the level picker dialog
- **THEN** the tree does not change
