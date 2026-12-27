# Design

## Context

Projects are created today through the modal `ProjectDialog`
(src/pinke/dialogs.py) opened from the overview toolbar or the File menu;
there is no project edit dialog. The overview table
(`ProjectListScreen` in src/pinke/app.py) shows the columns Project, CBS,
and Total; single click selects a row, double-click opens the project tab.
Storage maps `ProjectRow` (src/pinke/storage.py); the additive `_migrate()`
adds missing columns on startup, sqlalchemy-history versions every column
automatically, and undo/redo works on whole-database snapshots, so new
columns flow through versioning and undo without extra work. New mutating
storage methods must be registered in `UndoableStorage.MUTATING_METHODS`
(src/pinke/undo.py).

## Decisions

### Data model and storage

- `Project` (src/pinke/models.py) gains `sponsor`, `project_manager`,
  `location`, and `description` (the short description), all `str` defaulting
  to `""`, appended after the existing fields so existing constructions keep
  working.
- `ProjectRow` gains four `String` columns with `nullable=False`,
  `server_default=""`, `default=""` — the same pattern as the earlier
  `line_items.cbs_code` addition, so `_migrate()` adds them to old databases
  with empty values via `op.add_column`.
- New `Storage.update_project(project_id, name, cbs_template_id, sponsor="",
  project_manager="", location="", description="") -> Project | None`:
  validates the name through the shared `require_non_empty`, returns None
  when the project does not exist, and is registered in
  `MUTATING_METHODS` so the undo facade records it.
- A `_to_project(row)` helper centralizes the row-to-model conversion
  (previously duplicated in create/list/get) and is used by create, list,
  get, and update.
- Only the name is validated (non-empty); the four new fields are optional
  free text, stored as entered.

### UI: the detail panel

- New `ProjectEditorPanel(QWidget)` in src/pinke/app.py, placed in
  `ProjectListScreen` directly below the table (above the error label),
  initially hidden. It is pure presentation and input: the owning screen
  reads its fields and calls storage, mirroring how the screens already
  coordinate storage access.
- Fields: name (QLineEdit), CBS template (QComboBox, built-in first like the
  old dialog), sponsor, project manager, location, short description
  (QLineEdits); buttons Save, Delete, Close; a red error label for
  validation messages. All texts go through `tr()` and are re-applied in
  `retranslate()`.
- Two modes: edit ( `show_project(project)` fills the fields, Delete
  visible) and create (`show_new()` clears the fields, defaults the template
  to the built-in one, Delete hidden). The mode is exposed via
  `creating` and `project_id`.
- Interaction in `ProjectListScreen`:
  - Row click (`cellClicked`) and selection changes show the panel for that
    project; clicking an already-selected row reopens a closed panel.
  - Save: create mode calls `create_project`, edit mode calls
    `update_project`; on `ValidationError` the message goes to the panel's
    error label; on success the table refreshes, the saved project's row is
    selected, and the panel stays open in edit mode.
  - Delete: shares the existing confirmation helper with the toolbar Delete;
    on success the panel hides.
  - Close: hides the panel; the table selection is untouched.
  - Add project (toolbar/File menu): clears the table selection and opens
    the panel in create mode — the modal `ProjectDialog` is removed.
  - `refresh()` hides the panel when the project it shows no longer exists
    (e.g. after undoing a creation).
- Double-click still opens the project tab; the overview table keeps exactly
  its three columns.

### i18n

New literal msgids: "Sponsor", "Project manager", "Location",
"Short description", "Close" (Save/Delete/Name/CBS template/Project name
already exist). German msgstrs: "Auftraggeber", "Projektleiter", "Ort",
"Kurzbeschreibung", "Schließen". Workflow per AGENTS.md: pybabel extract,
update, fill msgstrs, compile; no variable-looked-up msgids are added, so
`_declare_variable_msgids()` needs no new entries.

## Alternatives considered

- **Keep the Add project dialog for creation**: rejected by the user — new
  projects are created through the panel as well.
- **Read-only panel with a separate edit dialog**: rejected by the user —
  the panel itself is the editor.
- **QTextEdit for the short description**: rejected — "Kurzbeschreibung" is
  a single-line QLineEdit, consistent with the other fields.

## Consequences

- `ProjectDialog` and its tests are deleted; creation-flow tests are
  rewritten against the panel.
- Old databases migrate automatically; versioning and undo cover the new
  columns without further changes.
