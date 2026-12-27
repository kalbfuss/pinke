# Spec Delta

## MODIFIED Requirements

### Requirement: Create a project with a non-empty name
The system SHALL allow creating a new project with a non-empty name and a
CBS template (defaulting to the built-in SIA BKP template) via the editable
detail panel right of the project overview table, opened from the toolbar or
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

## REMOVED Requirements

### Requirement: Show and edit project details below the table

## ADDED Requirements

### Requirement: Show and edit project details beside the table
The system SHALL show an editable detail panel right of the project overview
table when the user clicks a project row, displaying all project data (name,
CBS template, sponsor, project manager, location, short description). The
panel SHALL offer Save and Delete buttons and a close symbol in its
top-right corner, SHALL be closable again, and SHALL replace any modal
project edit dialog. The additional data SHALL NOT appear as table columns.

#### Scenario: Clicking a project row
- **WHEN** the user clicks a project's row in the overview table
- **THEN** the detail panel right of the table shows all of that project's data in editable fields

#### Scenario: Saving edited details
- **WHEN** the user changes fields in the detail panel and activates Save
- **THEN** the changed data is stored and shown again when the project is clicked later

#### Scenario: Closing via the corner symbol
- **WHEN** the user activates the close symbol in the panel's top-right corner
- **THEN** the panel is hidden and the project list remains usable

#### Scenario: Deleting from the detail panel
- **WHEN** the user activates Delete in the detail panel and confirms
- **THEN** the project is deleted like via the toolbar Delete action and the panel is hidden

### Requirement: Persist the description field height
The system SHALL edit the short description in a multi-line text field whose
height the user can adjust by dragging, and SHALL persist an adjusted height
so the field reopens at that height after a restart.

#### Scenario: Adjusting the height
- **WHEN** the user drags the description field's boundary to a new height, quits, and relaunches the application
- **THEN** the description field reopens at the adjusted height
