# Spec Delta

## ADDED Requirements

### Requirement: Adjust and persist the panel width
The system SHALL let the user adjust the detail panel's width by dragging
its left edge, with the table taking the remaining width, and SHALL persist
an adjusted width so the panel reopens at that width after a restart. The
panel SHALL NOT shrink below its minimum width.

#### Scenario: Dragging the left edge
- **WHEN** the user drags the panel's left edge
- **THEN** the panel width changes and the table takes the remaining width

#### Scenario: Adjusted width survives a restart
- **WHEN** the user adjusts the panel width, quits, and relaunches the application
- **THEN** the panel reopens at the adjusted width

#### Scenario: Minimum width is kept
- **WHEN** the user drags the left edge far to the left
- **THEN** the panel stops at its minimum width instead of collapsing
