# Proposal

## Why

Projects need phases (e.g. planning, execution, acceptance) alongside
subprojects. A phase is defined by an id, a position, a name, and a
description, and is managed in the project's detail view — oriented on the
subprojects table and its buttons.

## What Changes

- **Model/storage:** new `Phase` domain model and `project_phases` table
  (id, project_id FK cascade, name required, description, dense 0-based
  position; backfilled on open; included in snapshots/restore and the
  undo facade's `MUTATING_METHODS`). Storage methods `create_phase`,
  `update_phase`, `list_phases`, `delete_phase` (renumbers densely),
  `reorder_phases` (validates the id set).
- **UI:** a "Project phases" section in `ProjectEditorPanel`, directly below
  the subprojects section, mirroring it: read-only `ReorderableTree` with
  columns "Pos." (two digits, content-fitted) and "Name" (stretch),
  Add/Edit/Delete buttons, drag'n'drop reordering routed through the model
  (no nesting, no lost rows) with immediate renumbering and pending order
  stored first on Save, double-click = Edit, hidden in create mode. New
  `PhaseDialog` (add/edit, prefilled, min 480x320) using the phase storage
  methods.
- **i18n:** new msgids (labels, dialog titles, validation) with German
  translations; both domains compiled.
- **Tests:** storage CRUD/reorder/validation/backfill/snapshot, undo
  recording, dialog create/edit/reject, and UI tests (list, add, edit via
  button and double-click, delete with confirmation, drag reorder + save,
  hidden in create mode, German labels).

## Capabilities

### New Capabilities
- `project-management`: a new requirement "Define project phases per
  project" covering the model, the detail-view table with Add/Edit/Delete
  and drag'n'drop, and the dialog.

### Modified Capabilities
(none)

## Impact

- `src/pinke/models.py`, `storage.py`, `undo.py`, `panels.py`,
  `overview.py`, `dialogs.py`, `i18n.py`, locale catalogs;
  `tests/test_storage.py`, `tests/test_undo.py`, `tests/test_dialogs.py`,
  `tests/test_overview.py`. Full suite: 427 passed.
