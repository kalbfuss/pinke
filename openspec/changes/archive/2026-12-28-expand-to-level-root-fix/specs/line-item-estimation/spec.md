# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Expand the CBS hierarchy to a chosen level
The project detail cost tree SHALL offer an Expand-to-level toolbar action
that opens a menu directly below the toolbar button, listing every level
present in the tree as "Level 1", "Level 2", … up to the tree's maximum
depth (the project root node is level 1, top-level entries are level 2);
choosing a level shows exactly the rows up to that level, keeping the
expansion state for the session. The project root node SHALL follow the same
level rule as every other node.

#### Scenario: Show the first two levels
- **WHEN** the user opens the Expand-to-level menu and chooses Level 2
- **THEN** all rows up to level 2 (project node plus top-level entry rows) are visible and deeper nodes are collapsed

#### Scenario: Show only the top level
- **WHEN** the user opens the Expand-to-level menu and chooses Level 1
- **THEN** only the project root row is visible

#### Scenario: Collapsed project root is re-expanded by the action
- **WHEN** the user collapses the project root node manually and then chooses Level 3 in the Expand-to-level menu
- **THEN** the project root is expanded again and all rows up to level 3 are visible

#### Scenario: Choose a level beyond the tree depth
- **WHEN** the user chooses the highest level offered in the menu (the tree's maximum depth, at or beyond the deepest entry)
- **THEN** all nodes are expanded

#### Scenario: Cancel the level picker
- **WHEN** the user closes the Expand-to-level menu without choosing a level
- **THEN** the tree does not change

#### Scenario: Menu lists exactly the levels present in the tree
- **WHEN** the user opens the Expand-to-level menu of a tree with maximum depth 4
- **THEN** the menu contains exactly the entries Level 1, Level 2, Level 3, and Level 4
