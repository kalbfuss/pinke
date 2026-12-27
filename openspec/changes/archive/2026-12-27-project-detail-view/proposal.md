# Proposal

## Why

Projects currently store only a name and a CBS template reference, and the
only way to capture a project is a modal Add project dialog. Users need to
record typical project metadata (client, project manager, location, short
description) and to see and edit all project data in one place without
modal dialogs.

## What Changes

- Projects gain four stored fields: sponsor (Auftraggeber), project manager,
  location, and short description. They are not shown in the overview table.
- Clicking a project row in the overview table opens an editable detail
  panel below the table showing all project data (name, CBS template,
  sponsor, project manager, location, short description) with Save, Delete,
  and Close buttons. The panel can be closed again.
- The panel replaces modal project dialogs: the Add project dialog is
  removed, and new projects are created through the panel as well (Save
  creates, Delete removes, Close hides).
- Existing databases gain the four new columns on startup with empty values,
  without data loss; all changes remain versioned and undoable.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-management`: project creation moves from the modal Add project
  dialog into the detail panel; new requirements for the stored additional
  data and the editable, closable detail panel below the table.
- `app-shell`: the File menu's New project action opens the detail panel
  instead of the Add project dialog.
- `sqlite-persistence`: new requirement for storing the four additional
  project fields, including the additive migration of older databases.

## Impact

- `src/pinke/models.py`: `Project` gains four fields with empty defaults.
- `src/pinke/storage.py`: four new columns on `projects`, a `_to_project`
  helper, and a new `update_project` method (registered in
  `UndoableStorage.MUTATING_METHODS`).
- `src/pinke/app.py`: new `ProjectEditorPanel` widget; `ProjectListScreen`
  shows it below the table on row click; `ProjectDialog` import removed.
- `src/pinke/dialogs.py`: `ProjectDialog` removed.
- `src/pinke/locale/`: new msgids (Sponsor, Project manager, Location,
  Short description, Close) with German translations, recompiled catalogs.
- Tests in `tests/test_app.py`, `tests/test_dialogs.py`,
  `tests/test_storage.py` updated and extended.
