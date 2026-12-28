# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Compute the project total
The system SHALL display the project total as the sum of quantity × unit price over all line items, formatted as a currency amount per the active number format, on the project root row's "Grand total" cell of the line-item tree; the detail view header SHALL NOT show a separate "Total" line.

#### Scenario: Total with several line items
- **WHEN** a project has line items of 2 × 50.00 and 3 × 10.50
- **THEN** the displayed project total is 131.50

#### Scenario: Total of an empty project
- **WHEN** a project has no line items
- **THEN** the displayed project total is 0.00

## MODIFIED Requirements

### Requirement: Expand the CBS hierarchy to a chosen level
The project detail cost tree SHALL offer an Expand-to-level toolbar action
that opens a menu directly below the toolbar button, listing every level
present in the tree as "Level 1", "Level 2", … up to the tree's maximum
depth (the project root node is level 1, top-level entries are level 2);
choosing a level shows exactly the rows up to that level, keeping the
expansion state for the session.

#### Scenario: Show the first two levels
- **WHEN** the user opens the Expand-to-level menu and chooses Level 2
- **THEN** all rows up to level 2 (project node plus top-level entry rows) are visible and deeper nodes are collapsed

#### Scenario: Show only the top level
- **WHEN** the user opens the Expand-to-level menu and chooses Level 1
- **THEN** only the project root row is visible

#### Scenario: Choose a level beyond the tree depth
- **WHEN** the user chooses the highest level offered in the menu (the tree's maximum depth, at or beyond the deepest entry)
- **THEN** all nodes are expanded

#### Scenario: Cancel the level picker
- **WHEN** the user closes the Expand-to-level menu without choosing a level
- **THEN** the tree does not change

#### Scenario: Menu lists exactly the levels present in the tree
- **WHEN** the user opens the Expand-to-level menu of a tree with maximum depth 4
- **THEN** the menu contains exactly the entries Level 1, Level 2, Level 3, and Level 4

## ADDED Requirements

### Requirement: Project root node and decluttered detail header
The line-item tree SHALL have the project itself as its topmost node with the
CBS code "Project" (translated); all entry rows SHALL be children of that
node, and the project row SHALL show the aggregated project total in its
"Grand total" column. The header of the project detail view SHALL show only
the project title — no CBS template name next to it and no "Total" line under
the heading.

#### Scenario: Project node is the tree root
- **WHEN** a project detail view is shown
- **THEN** the topmost tree row carries the CBS code "Project" and all entry rows are its children

#### Scenario: Project node shows the project total
- **WHEN** a project has line items of 2 × 50.00 and 3 × 10.50
- **THEN** the project root row's "Grand total" column shows the sum 131.50 (formatted per the active number format)

#### Scenario: Header shows only the project title
- **WHEN** the project detail view is displayed
- **THEN** the project's name is shown as the heading, with no template name right of it and no total line under it
