# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Number and mark line items in the CBS hierarchy
When an entry has several line items, their displayed codes SHALL be
numbered `<code>.01`, `<code>.02`, ... (two-digit, starting at 01) in
storage order; a single line item SHALL show the plain code. Toolbar
buttons SHALL expand or collapse all entry nodes, with the state kept for
the session. A legacy line item whose CBS code belongs to an entry with
children SHALL be shown at that entry's node and marked with a warning icon.

#### Scenario: Numbering duplicate codes
- **WHEN** an entry has two line items assigned to its code
- **THEN** the line-item rows display the codes `<code>.01` and `<code>.02`

#### Scenario: Single item keeps the plain code
- **WHEN** an entry has exactly one line item
- **THEN** the line-item row displays the plain CBS code without a number

#### Scenario: Expand and collapse all
- **WHEN** the user activates the Collapse all toolbar button
- **THEN** all entry nodes are collapsed; activating Expand all expands them again

#### Scenario: Legacy higher-level code marked
- **WHEN** a stored line item has a CBS code of an entry with children
- **THEN** the line-item row is shown at that entry's node and marked with a warning icon
