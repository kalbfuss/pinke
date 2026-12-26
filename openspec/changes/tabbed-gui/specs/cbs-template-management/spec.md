# Spec Delta

## ADDED Requirements

### Requirement: Open a CBS template by double-click
The system SHALL open the entry editor of a CBS template in its own tab when the user double-clicks the template's row in the template table, focusing the existing tab if that template is already open.

#### Scenario: Double-clicking a template row
- **WHEN** the user double-clicks a template row in the CBS overview table
- **THEN** the template's entry editor is shown in its own tab (or the existing tab is focused)

## MODIFIED Requirements

### Requirement: Each action button appears only once and applies to the selection
The system SHALL show every action exactly once per CBS view — New, Rename, Open, Delete in the template overview tab and Add, Save, Up, Down, In, Out, Delete in a CBS editor tab — as icon actions with tooltips in the toolbar of the active tab, each applying to the currently selected row; no per-row action buttons SHALL be shown. The details of the selected entry SHALL be displayed in the form below the entry list. The former Back actions are removed because tab switching replaces them.

#### Scenario: Entry view buttons
- **WHEN** the entry view of a template is displayed in its tab
- **THEN** the actions Add, Save, Up, Down, In, Out, Delete each appear exactly once as toolbar icons and act on the selected entry row

#### Scenario: Template overview buttons
- **WHEN** the template overview tab is displayed
- **THEN** the actions New, Rename, Open, Delete each appear exactly once as toolbar icons and act on the selected template row, and the name input for new/rename is part of this overview

#### Scenario: Details of the selected entry below the list
- **WHEN** the user selects an entry row in the entry view
- **THEN** the selected entry's code, description, and parent are shown in the detail form below the entry list
