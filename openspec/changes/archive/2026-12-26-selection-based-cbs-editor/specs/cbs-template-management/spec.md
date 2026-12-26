# Spec Delta

## MODIFIED Requirements

### Requirement: List all CBS templates
The system SHALL show every stored CBS template in the CBS management view, including the built-in SIA BKP template, and SHALL allow selecting a template by clicking its row (the selected row is highlighted).

#### Scenario: Viewing the template list
- **WHEN** the CBS management view is displayed
- **THEN** every stored template is listed by name

#### Scenario: Selecting a template
- **WHEN** the user clicks a template's row in the template list
- **THEN** that template is selected (highlighted) and the action buttons apply to it

### Requirement: Rename a CBS template
The system SHALL allow renaming a template via the name input in the template overview and a single Rename button that applies to the selected template, subject to the same non-empty, unique name rule as creation.

#### Scenario: Renaming a template
- **WHEN** the user selects a template, enters a valid new name in the overview's name input, and activates Rename
- **THEN** the template is renamed and the new name is shown in the template list

#### Scenario: Rename without a selection
- **WHEN** the user activates Rename without a selected template
- **THEN** nothing is renamed and an error message is shown

### Requirement: Delete a CBS template
The system SHALL delete a user-created template via a single Delete button that applies to the selected template, and SHALL NOT allow deleting the built-in SIA BKP template. Deleting a template SHALL NOT delete or change projects or line items; existing line items keep their stored CBS code as plain text.

#### Scenario: Deleting a user-created template
- **WHEN** the user selects a user-created template and activates Delete
- **THEN** the template and its entries are removed; projects and line items remain unchanged

#### Scenario: Built-in template cannot be deleted
- **WHEN** the user selects the built-in SIA BKP template and activates Delete
- **THEN** the template is not deleted and an error message is shown

### Requirement: Edit and remove entries
The system SHALL allow editing an entry's code, description, and parent selection-based: selecting an entry row shows its details in the form below the entry list, and a single Save button applies the form to the selected entry (subject to the same code-uniqueness and parent rules); a single Delete button removes the selected entry. Removing an entry SHALL NOT change existing line items, which keep their stored code.

#### Scenario: Editing an entry
- **WHEN** the user changes an entry's description and confirms
- **THEN** the entry shows the new description

#### Scenario: Editing an entry from the entry list
- **WHEN** the user selects an entry row, changes the code or description in the detail form below the list, and activates Save
- **THEN** the entry is updated with the new values and shown in the list

#### Scenario: Removing an entry
- **WHEN** the user selects an entry and activates Delete
- **THEN** the entry is removed from the template; line items that referenced its code keep their code

### Requirement: Insert an entry at any hierarchy position
The system SHALL allow inserting a new entry via a single Add button below the entry list, using the detail form: top level or under a chosen parent entry, where it appears at the end of its sibling group; the user can then reorder it with the move up/down buttons.

#### Scenario: Inserting a child entry
- **WHEN** the user fills the detail form, chooses a parent entry in the parent picker, and activates Add
- **THEN** the new entry is inserted as the last child of that parent

#### Scenario: Inserting a top-level entry and moving it
- **WHEN** the user activates Add with the parent picker at "top level" and then moves the new entry up/down
- **THEN** the entry appears at the chosen position among the top-level entries

## ADDED Requirements

### Requirement: Each action button appears only once and applies to the selection
The system SHALL show every action button exactly once per CBS view — New, Rename, Open, Delete in the template overview and Add, Save, Up, Down, In, Out, Delete in the entry view — below the list, each applying to the currently selected row; no per-row action buttons SHALL be shown. The details of the selected entry SHALL be displayed in the form below the entry list.

#### Scenario: Entry view buttons
- **WHEN** the entry view of a template is displayed
- **THEN** the buttons Add, Save, Up, Down, In, Out, Delete each appear exactly once and act on the selected entry row

#### Scenario: Template overview buttons
- **WHEN** the template overview is displayed
- **THEN** the buttons New, Rename, Open, Delete each appear exactly once and act on the selected template row, and the name input for new/rename is part of this overview

#### Scenario: Details of the selected entry below the list
- **WHEN** the user selects an entry row in the entry view
- **THEN** the selected entry's code, description, and parent are shown in the detail form below the entry list
