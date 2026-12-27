# Spec Delta

## ADDED Requirements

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
