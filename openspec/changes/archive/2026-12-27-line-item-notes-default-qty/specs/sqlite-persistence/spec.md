# sqlite-persistence Delta

## ADDED Requirements

### Requirement: Persist line-item notes
The system SHALL store each line item's free-text notes in a
`line_items.notes` column (empty string default), adding the column to
existing databases with empty values for all previously stored line items.

#### Scenario: Old database is migrated
- **WHEN** an existing database without the `notes` column is opened
- **THEN** the column is added and every existing line item gets empty notes

#### Scenario: Notes roundtrip
- **WHEN** a line item is saved with notes text
- **THEN** the notes are stored and returned with the line item
