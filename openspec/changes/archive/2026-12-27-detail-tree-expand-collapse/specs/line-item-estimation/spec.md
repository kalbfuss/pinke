# Spec Delta

## ADDED Requirements

### Requirement: Expand and collapse a single entry node
The project detail cost tree SHALL offer Expand and Collapse toolbar
actions that expand or collapse only the selected entry node. A selected
line-item row or an empty selection leaves the tree unchanged.

#### Scenario: Expand the selected entry
- **WHEN** the user selects a collapsed entry row with children and triggers Expand
- **THEN** only that entry's children become visible and all other nodes keep their expansion state

#### Scenario: Collapse the selected entry
- **WHEN** the user selects an expanded entry row and triggers Collapse
- **THEN** only that entry's children are hidden and the entry row stays visible

#### Scenario: No expandable selection
- **WHEN** a line-item row is selected or no row is selected and the user triggers Expand or Collapse
- **THEN** the tree does not change

### Requirement: Expand the CBS hierarchy to a chosen level
The project detail cost tree SHALL offer an Expand-to-level toolbar action
that asks for a 1-based level (top-level entries are level 1) and then
shows exactly the rows up to that level, keeping the expansion state for
the session.

#### Scenario: Show the first two levels
- **WHEN** the user chooses level 2
- **THEN** all entry and line-item rows up to level 2 are visible and deeper nodes are collapsed

#### Scenario: Show only the top level
- **WHEN** the user chooses level 1
- **THEN** only the top-level entry rows are visible

#### Scenario: Choose a level beyond the tree depth
- **WHEN** the user chooses a level deeper than the deepest entry
- **THEN** all nodes are expanded

#### Scenario: Cancel the level picker
- **WHEN** the user cancels the level picker dialog
- **THEN** the tree does not change
