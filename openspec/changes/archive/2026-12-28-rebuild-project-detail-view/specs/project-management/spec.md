# project-management Delta

## ADDED Requirements

### Requirement: Structure of the rebuilt project detail view
The project detail view (the panel right of the overview tree) SHALL be laid
out top to bottom as: an X close button in the top-right corner; a form with
the fields Name, Folder, CBS template, Currency, Sponsor, Project manager,
and Location in this order; the "Short description" text editor whose height
the user adjusts with the mouse at its bottom edge (visible grip, persisted);
directly flush under it the "Subprojects" section (label, normal gap, a
table with the columns "Pos." and "Name", then the Add/Edit/Delete buttons);
a normal gap; the "Project phases" section with the same structure; and last
the Save and Delete buttons. Both tables SHALL show the position as two
digits ("01", "02", …), the "Pos." column SHALL be exactly as wide as its
content requires, and the "Name" column SHALL take the remaining width. The
panel SHALL appear right of the projects table, its width SHALL be
adjustable and persisted, and when the window height is not sufficient for
all content a vertical scrollbar SHALL appear (horizontal scrollbar off).
Changes in the panel — including subproject and phase reordering — SHALL be
stored only when the user activates Save.

#### Scenario: Element order of the rebuilt detail view
- **WHEN** the project detail view is shown
- **THEN** the elements appear in the order: close button top-right, Name, Folder, CBS template, Currency, Sponsor, Project manager, Location, Short description editor, Subprojects label/table/Add-Edit-Delete, Project phases label/table/Add-Edit-Delete, Save, Delete

#### Scenario: Tables fit their columns
- **WHEN** the project detail view lists subprojects or phases
- **THEN** the "Pos." column is exactly as wide as its two-digit content and the "Name" column takes the remaining width of the table

#### Scenario: Vertical scrollbar only when needed
- **WHEN** the window is too short for all panel content
- **THEN** the detail view shows a vertical scrollbar and every element stays reachable; at sufficient height no scrollbar appears and no horizontal scrollbar ever appears

#### Scenario: Adjusted editor height persists
- **WHEN** the user drags the bottom edge of the "Short description" editor to a new height and restarts the application
- **THEN** the editor reopens at the adjusted height
