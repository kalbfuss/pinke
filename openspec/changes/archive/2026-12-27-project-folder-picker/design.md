# Design

## Folder picker in the project panel (app.py, ProjectEditorPanel)

- The panel gains a `folder_label` and a `folder_combo` (QComboBox) placed
  directly below the name row in the form layout — below the panel's title
  field, above the CBS template row. Creation order matches the visual order
  so the default tab order stays correct.
- `_load_folders()` fills the combo, following the established pattern of the
  CBS entry parent picker: the first entry is `tr(TOP_LEVEL_LABEL)`
  ("top level") with `userData=None` (no folder), then every folder in
  hierarchical order — parents before children, siblings sorted by name —
  with the label indented by `INDENT * depth` and `userData=folder.id`.
  Depths are computed from the parent chain of `storage.list_folders()`.
- `selected_folder_id()` returns the picked folder id, or None for the
  top-level entry (`int(data) if data is not None else None`, same as the
  CBS parent picker).
- `show_new(folder_id)` preselects the target folder the panel was opened
  from; `show_project(project)` preselects `project.folder_id`. Both reload
  the combo first so newly created folders appear.
- `retranslate()` sets the label to `tr("Folder")` (new msgid, German
  "Ordner"); the top-level entry reuses the existing "top level" msgid.
- `field_values()` deliberately does NOT include the folder: the storage
  `update_project` has no folder parameter, and the folder is handled
  separately by the owning screen (see below).

## Save behavior (app.py, ProjectListScreen._save_panel)

- Create mode: `create_project(folder_id=self.panel.selected_folder_id(),
  **values)` — the picked folder replaces the panel's `folder_id` attribute
  as the target; the attribute stays for preselection and compatibility.
- Edit mode: `update_project(...)` as today; afterwards, when
  `selected_folder_id()` differs from the returned project's `folder_id`,
  `move_project(project.id, picked)` reassigns the folder (index None =
  appended at the end of the target group, matching a drop onto a folder
  row). No storage changes are needed: both methods exist and validate the
  folder (`_require_folder_parent`), so a folder deleted meanwhile surfaces
  as a ValidationError in the panel's error label.
- Undo granularity: the recording facade skips no-op calls, so changing only
  the folder records exactly one undo step (the `update_project` no-op is not
  recorded, `move_project` is). Changing fields and folder in one Save
  records two steps (update + move); this is accepted to avoid sentinel
  parameters in the storage API.
- Visibility: after a save whose target folder is not None, the screen
  discards that folder from `self._collapsed` (as create mode already does)
  so the saved or moved project is visible in the tree.

## i18n

- One new msgid: "Folder" (panel label). German msgstr "Ordner". The
  top-level entry reuses "top level" ("Oberste Ebene"). pybabel
  extract/update/compile cycle for both domains per AGENTS.md.

## Out of scope

- No folder picker in the folder panel (reparenting folders stays
  drag'n'drop + Cut/Paste only).
- No storage, model, or validation changes.
- The picker applies on Save only; changing the combo does not move the
  project immediately and does not change the tree selection.
