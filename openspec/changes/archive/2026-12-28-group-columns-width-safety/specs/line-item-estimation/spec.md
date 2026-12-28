# line-item-estimation Delta

## ADDED Requirements

### Requirement: Dynamic group columns stay out of the persisted column configuration
The items tree's dynamic group columns (the phase/subproject columns appended
beyond the configured columns) SHALL take part in the automatic layout but SHALL
NOT be persisted in the column width or order settings, and they SHALL NOT
break capturing, saving, or restoring the configured columns' widths and order.

#### Scenario: Group columns with persisted column settings
- **WHEN** the items tree shows dynamic group columns and persisted column widths/order exist
- **THEN** opening the project, dragging a configured column, and saving a line item all work without error, the tree shows its rows, and the persisted width/order contain only the configured columns
