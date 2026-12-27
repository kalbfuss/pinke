# line-item-estimation Delta

## REMOVED Requirements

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

## MODIFIED Requirements

### Requirement: Expand the CBS hierarchy to a chosen level
The project detail cost tree SHALL offer an Expand-to-level toolbar action
that opens a menu directly below the toolbar button, listing every level
present in the tree as "Level 1", "Level 2", … up to the tree's maximum
depth (top-level entries are level 1); choosing a level shows exactly the
rows up to that level, keeping the expansion state for the session.

#### Scenario: Show the first two levels
- **WHEN** the user opens the Expand-to-level menu and chooses Level 2
- **THEN** all entry and line-item rows up to level 2 are visible and deeper nodes are collapsed

#### Scenario: Show only the top level
- **WHEN** the user opens the Expand-to-level menu and chooses Level 1
- **THEN** only the top-level entry rows are visible

#### Scenario: Choose a level beyond the tree depth
- **WHEN** the user chooses the highest level offered in the menu (the tree's maximum depth, at or beyond the deepest entry)
- **THEN** all nodes are expanded

#### Scenario: Cancel the level picker
- **WHEN** the user closes the Expand-to-level menu without choosing a level
- **THEN** the tree does not change

#### Scenario: Menu lists exactly the levels present in the tree
- **WHEN** the user opens the Expand-to-level menu of a tree with maximum depth 4
- **THEN** the menu contains exactly the entries Level 1, Level 2, Level 3, and Level 4
