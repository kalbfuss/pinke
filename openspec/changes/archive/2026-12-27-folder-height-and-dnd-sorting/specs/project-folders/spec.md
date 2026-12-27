# project-folders Delta

## ADDED Requirements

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
