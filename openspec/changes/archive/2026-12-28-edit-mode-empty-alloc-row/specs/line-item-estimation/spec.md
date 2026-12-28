# line-item-estimation Delta

## ADDED Requirements

### Requirement: Edit mode of the allocation table ends with an empty row
Opening an existing line item in the line-item panel SHALL show its stored
allocation rows followed by one empty row at the end of the allocation table,
so further cost rows can be added; filling the last row SHALL append the
next empty row automatically, as in create mode.

#### Scenario: Existing item can be extended with another cost row
- **WHEN** the user opens an existing line item whose allocation table rows are all filled
- **THEN** the table ends with one empty row, and filling it and activating Save stores the additional allocation row
