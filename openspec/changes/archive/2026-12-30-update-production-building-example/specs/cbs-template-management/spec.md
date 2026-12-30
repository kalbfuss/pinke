# Spec Delta

## MODIFIED Requirements

### Requirement: Import the bundled examples on first start
The system SHALL ship the built-in CBS templates as `.pinke` template containers in `<workspace>/examples/cbs templates/` and example projects as `.pinke` project containers in `<workspace>/examples/projects/`. When the application starts with an empty database (no projects, no templates, and no folders), the system SHALL first import every template container from `cbs templates/` into a template folder named "Examples" in the CBS overview, then import every project container from `projects/` into a project folder named "Examples" in the project overview (templates first, so project packages resolve the built-in template UUID). Within each subfolder the containers SHALL be imported sorted by filename; containers of the other kind SHALL be skipped. On later starts (non-empty database) or when a subfolder is missing, the system SHALL NOT import anything from it. Currently `cbs templates/` contains only the SIA BKP (`SIA-BKP.pinke`); `projects/` contains three BKP-based example projects (office building and production building with phases, subprojects, and allocations, production cell in an existing building).

#### Scenario: First launch on an empty database
- **WHEN** the application starts with a fresh, empty database and the examples subfolders exist
- **THEN** the template folder "Examples" contains the SIA BKP template, marked as built-in with the fixed UUID `437799a5-4f6b-4692-8bac-90b16c5961e5` and the full BKP hierarchy (e.g. chapter `2` with group `21`, trade `211`, and sub-position `211.0` linked as parent and child), and the project folder "Examples" contains the example projects, each referencing the built-in SIA BKP template

#### Scenario: Office building example shows phases and subprojects
- **WHEN** the application starts with a fresh, empty database and the examples subfolders exist
- **THEN** the imported office building example project contains the phases "Planung" and "Ausführung", the subprojects "Grundausbau", "Büros", "Kantine", and "Auditorium", and line items whose quantities are allocated across phase/subproject combinations, each allocation naming both a phase and a subproject, with the "Planung" phase carrying only indirect costs

#### Scenario: Production building example shows phases and subprojects
- **WHEN** the application starts with a fresh, empty database and the examples subfolders exist
- **THEN** the imported production building example project contains the phases "Planung", "Überbrückung", and "Ausführung", the subprojects "Grundausbau", "Synthese", "Aufreinigung", and "Isolation", and line items whose quantities are allocated across phase/subproject combinations, each allocation naming both a phase and a subproject, with the fee items split across all three phases and the "Planung" and "Überbrückung" phases carrying only indirect costs

#### Scenario: Example line items reference lowest-level CBS entries
- **WHEN** the bundled example projects are imported into an empty database
- **THEN** every line item's CBS code resolves to an existing entry of the referenced template that has no child entries, so no example row carries the legacy warning ("CBS code is not a lowest-level entry")

#### Scenario: Second start does not re-import
- **WHEN** the application starts again on the now non-empty database
- **THEN** no additional folder, template, or project is created and the existing "Examples" folders and their contents are unchanged

#### Scenario: Missing examples subfolder
- **WHEN** the application starts with an empty database but `examples/cbs templates/` or `examples/projects/` does not exist
- **THEN** nothing is imported from the missing subfolder; the other subfolder is still imported and the database is no longer empty
