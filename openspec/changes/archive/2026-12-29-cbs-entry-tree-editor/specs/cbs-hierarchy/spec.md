# cbs-hierarchy Delta

## MODIFIED Requirements

### Requirement: Show entry rows left-aligned and indented by depth
The system SHALL display each entry of a CBS template as a node of the entry tree (QTreeWidget), left-aligned, with child nodes indented one level deeper under their parent (native tree indentation, top-level entries at the left edge); the selected node is highlighted.

#### Scenario: Entry rows in the CBS entry view
- **WHEN** the entry tree of a CBS template is shown
- **THEN** every entry node's text starts at the left edge of its depth level in the tree

#### Scenario: Selected row highlighted
- **WHEN** an entry node is selected in the entry tree
- **THEN** the whole row of that node is highlighted

## ADDED Requirements

### Requirement: Expand and collapse the entry tree
Nodes of the entry tree that have children SHALL be expandable and collapsible (disclosure triangle); the expansion state SHALL be kept while the tab is open. The toolbar SHALL offer Expand all, Collapse all, and Expand to level… (a menu listing Level 1 up to the tree's maximum depth), expanding exactly the nodes above the chosen level.

#### Scenario: Collapsing and expanding a node
- **WHEN** the user clicks the disclosure triangle of a node with children
- **THEN** its child nodes are hidden (collapsed) or shown again (expanded)

#### Scenario: Expand all and collapse all
- **WHEN** the user activates Expand all or Collapse all in the entry editor toolbar
- **THEN** every node with children is expanded or collapsed

#### Scenario: Expand to level
- **WHEN** the user opens the Expand to level… menu of a tree with maximum depth 3 and chooses Level 2
- **THEN** all nodes above level 2 are expanded and nodes at level 2 and deeper are collapsed
