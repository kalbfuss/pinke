# Proposal

## Why

The subprojects table in the project detail view should be clearer and more
practical: the first column should be labelled "Pos." (position), its width
should fit the two-digit numbers while "Name" takes the remaining width,
existing subprojects should be editable via an "Edit" button (double-click on
a row does the same), and the add/edit dialog should be comfortably large.

## What Changes

- **Header/columns** (`panels.py`): the subprojects tree's first column header
  becomes "Pos." (msgid, translated; was "No."). Column 0 uses
  `ResizeToContents`, column 1 `Stretch`, so "Pos." fits its content and
  "Name" takes the rest. Positions stay two digits ("01", "02", …).
- **Edit** (`panels.py`, `overview.py`, `dialogs.py`, `storage.py`): new "Edit"
  button between Add and Delete; `ProjectListScreen._edit_subproject` opens
  `SubprojectDialog` in edit mode (prefilled name/description, title "Edit
  subproject") for the selected row and refreshes the list on accept.
  Double-clicking a row (`itemDoubleClicked`) is equivalent. New
  `Storage.update_subproject` (validated name, description kept, id and
  position unchanged), registered in `UndoableStorage.MUTATING_METHODS`.
- **Dialog size** (`dialogs.py`): `SubprojectDialog` gets a minimum size of
  480x320 so name and description are comfortable to edit.
- **i18n:** new msgids "Pos.", "Edit", "Edit subproject",
  "subproject does not exist" (German catalog filled, both domains compiled).
- **Tests:** header/button assertions updated; new tests for the column
  resize modes, dialog minimum size, edit via button (prefill + update keeps
  id/position), edit via double-click, edit without selection, storage
  `update_subproject`, and its undo recording.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: "Create and list subprojects in the project detail
  view" — "Pos." header with content-fitted width and stretching "Name"
  column, an Edit button plus double-click editing, and a sufficiently large
  subproject dialog.

## Impact

- `src/pinke/panels.py`, `src/pinke/overview.py`, `src/pinke/dialogs.py`,
  `src/pinke/storage.py`, `src/pinke/undo.py`, `src/pinke/i18n.py`, locale
  catalogs; `tests/test_overview.py`, `tests/test_storage.py`,
  `tests/test_undo.py`. Full suite: 409 passed.
