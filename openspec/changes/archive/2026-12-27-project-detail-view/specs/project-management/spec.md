# Spec Delta

## MODIFIED Requirements

### Requirement: Create a project with a non-empty name
The system SHALL allow creating a new project with a non-empty name and a
CBS template (defaulting to the built-in SIA BKP template) via the editable
detail panel below the project overview table, opened from the toolbar or
the File menu, and SHALL reject an empty name.

#### Scenario: Creating a project successfully
- **WHEN** the user opens the detail panel for a new project, enters a non-empty name, and activates Save
- **THEN** the project is created with the built-in SIA BKP template, stored, and appears in the project list

#### Scenario: Creating a project with another CBS template
- **WHEN** the user enters a non-empty name, picks a different template in the detail panel, and activates Save
- **THEN** the project is created with that template, stored, and appears in the project list

#### Scenario: Rejecting an empty name
- **WHEN** the user activates Save in the detail panel with an empty name
- **THEN** no project is created and an error message is shown in the panel

## ADDED Requirements

### Requirement: Show and edit project details below the table
The system SHALL show an editable detail panel below the project overview
table when the user clicks a project row, displaying all of the project's
data: name, CBS template, sponsor, project manager, location, and short
description. The panel SHALL offer Save, Delete, and Close buttons, SHALL be
closable again, and SHALL replace any modal project edit dialog. The
additional data (sponsor, project manager, location, short description)
SHALL NOT be displayed as columns of the overview table.

#### Scenario: Clicking a project row
- **WHEN** the user clicks a project's row in the overview table
- **THEN** the detail panel below the table shows all of that project's data in editable fields

#### Scenario: Saving edited details
- **WHEN** the user changes fields in the detail panel and activates Save
- **THEN** the changed data is stored and shown again when the project is clicked later

#### Scenario: Closing the detail panel
- **WHEN** the user activates Close in the detail panel
- **THEN** the panel is hidden and the project list remains usable

#### Scenario: Deleting from the detail panel
- **WHEN** the user activates Delete in the detail panel and confirms
- **THEN** the project is deleted like via the toolbar Delete action and the panel is hidden
