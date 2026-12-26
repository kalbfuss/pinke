# Delta for cbs-template-management

## MODIFIED Requirements

### Requirement: List all CBS templates
The system SHALL show every stored CBS template in the CBS management view as a table widget (QTableWidget) with a header row and the columns Template and Kind (built-in or user), including the built-in SIA BKP template, and SHALL allow selecting a template by clicking its row (the selected row is highlighted).

#### Scenario: Viewing the template list
- **WHEN** the CBS management view is displayed
- **THEN** every stored template is listed by name in the table

#### Scenario: Selecting a template
- **WHEN** the user clicks a template's row in the template table
- **THEN** that template is selected (highlighted) and the toolbar buttons apply to it

#### Scenario: Template table has a header row
- **WHEN** the CBS management view is displayed
- **THEN** the template table shows a header row with the columns Template and Kind above the rows

### Requirement: Show entries in a table
The system SHALL show the entries of a CBS template in a table widget (QTableWidget) with a header row and the columns Code and Description; rows are selectable (selected row highlighted).

#### Scenario: Entry table with header
- **WHEN** the entry view of a template is displayed
- **THEN** the entries are shown as rows of a table widget under a header row with the columns Code and Description

#### Scenario: Selecting an entry row in the table
- **WHEN** the user clicks a cell of an entry row in the entry table
- **THEN** the whole row is selected (highlighted) and its details appear in the form below the list
