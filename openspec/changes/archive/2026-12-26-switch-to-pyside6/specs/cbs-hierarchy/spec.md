# Delta for cbs-hierarchy

## MODIFIED Requirements

### Requirement: Show entry rows left-aligned and indented by depth
The system SHALL display each entry row of a CBS template in the table widget (QTableWidget) left-aligned, with the code cell shifted right according to the entry's depth in the hierarchy (top-level entries at the left edge); the selected row is highlighted.

#### Scenario: Entry rows in the CBS entry view
- **WHEN** the entry list of a CBS template is shown
- **THEN** every row's text starts at the left edge of its row, indented by its hierarchy depth

#### Scenario: Selected row highlighted
- **WHEN** an entry row is selected in the entry table
- **THEN** all cells of that row are highlighted
