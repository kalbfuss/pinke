# line-item-estimation Delta

## MODIFIED Requirements

### Requirement: Number and mark line items in the CBS hierarchy
Line items assigned to a CBS entry SHALL be numbered consecutively in
storage order, starting at 1; the number SHALL be displayed with two
digits, so the displayed codes are `<code>.01`, `<code>.02`, ... — also
when the entry has only one line item. Toolbar buttons SHALL expand or
collapse all entry nodes, with the state kept for the session. A legacy
line item whose CBS code belongs to an entry with children SHALL be shown at
that entry's node and marked with a warning icon.

#### Scenario: Numbering duplicate codes
- **WHEN** an entry has two line items assigned to its code
- **THEN** the line-item rows display the codes `<code>.01` and `<code>.02`

#### Scenario: Single item keeps the plain code
- **WHEN** an entry has exactly one line item
- **THEN** the line-item row displays `<code>.01` — the numbering starts at 01 (two digits) also for a single item

#### Scenario: Expand and collapse all
- **WHEN** the user activates the Collapse all toolbar button
- **THEN** all entry nodes are collapsed; activating Expand all expands them again

#### Scenario: Legacy higher-level code marked
- **WHEN** a stored line item has a CBS code of an entry with children
- **THEN** the line-item row is shown at that entry's node and marked with a warning icon
