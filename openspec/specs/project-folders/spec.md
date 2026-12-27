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
