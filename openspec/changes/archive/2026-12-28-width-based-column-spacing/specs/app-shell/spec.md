# app-shell Delta

## REMOVED Requirements

### Requirement: Uniform padding inside table cells

## ADDED Requirements

### Requirement: Column width provides the spacing between columns
Every table and tree SHALL size each column from its content plus a fixed
spacing allowance, so the content is fully visible and keeps sufficient
distance to the neighboring columns; no stylesheet cell padding SHALL be
used for this. Columns SHALL never become narrower than their content, and
the user SHALL still be able to adjust column widths by dragging header
boundaries.

#### Scenario: Content fully visible with spacing to neighbors
- **WHEN** a column's width is derived from its content
- **THEN** the width is the content plus the spacing allowance, so the content is fully shown and neighboring column contents keep sufficient distance

#### Scenario: Never narrower than the content
- **WHEN** the user drags a column boundary below the content-based minimum
- **THEN** the column stops at the minimum (content plus allowance), never narrower than its content

#### Scenario: Resizing still works and persists
- **WHEN** the user drags a column boundary of a resizable table (e.g. the project overview) to a width above the minimum
- **THEN** the column takes the dragged width and the width is persisted across restarts, exactly as before
