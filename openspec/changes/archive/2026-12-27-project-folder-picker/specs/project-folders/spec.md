# project-folders Delta

## ADDED Requirements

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
