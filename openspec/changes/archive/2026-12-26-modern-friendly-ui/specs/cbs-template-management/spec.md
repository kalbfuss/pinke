# Spec Delta

## MODIFIED Requirements

### Requirement: List all CBS templates
The system SHALL show every stored CBS template in the CBS management view as a table with a header row and the columns Template and Kind (built-in or user), including the built-in SIA BKP template, and SHALL allow selecting a template by clicking its row (the selected row is highlighted).

#### Scenario: Viewing the template list
- **WHEN** the CBS management view is displayed
- **THEN** every stored template is listed by name in the table

#### Scenario: Selecting a template
- **WHEN** the user clicks a template's row in the template table
- **THEN** that template is selected (highlighted) and the toolbar buttons apply to it

#### Scenario: Template table has a header row
- **WHEN** the CBS management view is displayed
- **THEN** the template table shows a header row with the columns Template and Kind above the rows

### Requirement: Each action button appears only once and applies to the selection
The system SHALL show every action button exactly once per CBS view — New, Rename, Open, Delete in the template overview and Add, Save, Up, Down, In, Out, Delete in the entry view — in the view's toolbar, each applying to the currently selected row; no per-row action buttons SHALL be shown. The details of the selected entry SHALL be displayed in the form below the entry list.

#### Scenario: Entry view buttons
- **WHEN** the entry view of a template is displayed
- **THEN** the toolbar shows the buttons Add, Save, Up, Down, In, Out, Delete each exactly once and they act on the selected entry row

#### Scenario: Template overview buttons
- **WHEN** the template overview is displayed
- **THEN** the toolbar shows the buttons New, Rename, Open, Delete each exactly once and they act on the selected template row, and the name input for new/rename is part of this overview

#### Scenario: Details of the selected entry below the list
- **WHEN** the user selects an entry row in the entry view
- **THEN** the selected entry's code, description, and parent are shown in the detail form below the entry list

## ADDED Requirements

### Requirement: Show entries in a table
The system SHALL show the entries of a CBS template in a table with a header row and the columns Code and Description; rows are selectable (selected row highlighted).

#### Scenario: Entry table with header
- **WHEN** the entry view of a template is displayed
- **THEN** the entries are shown as table rows under a header row with the columns Code and Description

#### Scenario: Selecting an entry row in the table
- **WHEN** the user clicks a cell of an entry row in the entry table
- **THEN** the whole row is selected (highlighted) and its details appear in the form below the list
