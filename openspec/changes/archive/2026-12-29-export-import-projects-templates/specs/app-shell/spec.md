# Spec Delta

## ADDED Requirements

### Requirement: Integrate export and import commands in application menus
Beyond the existing menu actions, the system SHALL add Export project… and Import project… to the File menu and Export CBS template… and Import CBS template… to the CBS menu. Export commands SHALL act on the selected or open object, and project export SHALL ask whether to include the assigned CBS template. Import commands SHALL open a native file dialog for `.pinke` archives.

#### Scenario: Keeping existing menu actions
- **WHEN** the user opens the File, CBS, or Help menu after the change
- **THEN** all previous actions remain available alongside the new export and import commands

#### Scenario: Exporting from the menus
- **WHEN** the user picks Export project… with a selected or open project, or Export CBS template… with a selected or open template
- **THEN** a native save dialog for a `.pinke` archive is shown for that object, followed by the template-inclusion question for project export

#### Scenario: Importing from the menus
- **WHEN** the user picks Import project… in the File menu or Import CBS template… in the CBS menu
- **THEN** a native open dialog filtered to `.pinke` archives is shown and the selected package enters the corresponding validated import flow

#### Scenario: Exporting without a selection
- **WHEN** the user invokes an export command without a selected or open object of the requested kind
- **THEN** no file dialog or archive is created and a localized selection error is shown

### Requirement: Open Pinke containers from the Linux desktop
On Linux, the application integration SHALL register `application/vnd.pinke.export` for the Pinke magic and `*.pinke`, provide a desktop entry that invokes `pinke --import PATH`, and allow the user to make Pinke the default handler for this MIME type. Associations for `application/zip` and other file types SHALL remain unchanged.

#### Scenario: Resolving the container MIME type
- **WHEN** the desktop MIME database includes the Pinke integration and inspects a file with the Pinke header
- **THEN** the file is recognized as `application/vnd.pinke.export` rather than generic `application/zip`

#### Scenario: Opening a container with Pinke
- **WHEN** the user opens a `.pinke` file with Pinke as the default handler
- **THEN** the desktop entry invokes `pinke --import PATH` with the exact file path and the validated import flow starts

#### Scenario: Preserving other ZIP associations
- **WHEN** the user opens an ordinary `.zip` file after installing the Pinke integration
- **THEN** its existing application association remains unchanged
