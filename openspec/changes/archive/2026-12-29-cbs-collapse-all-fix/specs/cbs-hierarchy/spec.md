# cbs-hierarchy Delta

## MODIFIED Requirements

### Requirement: Expand and collapse the entry tree
Nodes of the entry tree that have children SHALL be expandable and collapsible (disclosure triangle); the expansion state SHALL be kept while the tab is open. The toolbar SHALL offer Expand all, Collapse all, and Expand to level… (a menu listing Level 1 up to the tree's maximum depth), expanding exactly the nodes above the chosen level. The actions SHALL respond immediately even for large templates (e.g. the built-in SIA BKP with hundreds of entries): the collapsible-node set SHALL be derived from a single entries query, not one query per entry.

#### Scenario: Collapsing and expanding a node
- **WHEN** the user clicks the disclosure triangle of a node with children
- **THEN** its child nodes are hidden (collapsed) or shown again (expanded)

#### Scenario: Expand all and collapse all
- **WHEN** the user activates Expand all or Collapse all in the entry editor toolbar
- **THEN** every node with children is expanded or collapsed

#### Scenario: Expand to level
- **WHEN** the user opens the Expand to level… menu of a tree with maximum depth 3 and chooses Level 2
- **THEN** all nodes above level 2 are expanded and nodes at level 2 and deeper are collapsed

#### Scenario: Collapse all responds immediately on a large template
- **WHEN** the entry tree of the built-in SIA BKP template (hundreds of entries) is fully expanded and the user activates Collapse all
- **THEN** every node with children collapses without a noticeable delay (the entries are read once, not once per entry)
