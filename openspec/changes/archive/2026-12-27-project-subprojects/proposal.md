# Proposal

## Why

Projects currently consist of line items only. Larger projects need to be
split into subprojects (e.g. by building part or phase). A subproject is
defined by its name and a description, belongs to exactly one project, and
is numbered sequentially within that project. Subprojects are created in
the project's detail view.

## What Changes

- **Data model:** new `Subproject` domain model (`project_id`, `name`,
  `description`) and a `subprojects` table (`id`, `project_id` FK with
  cascade delete, `name`, `description`), versioned like the other data
  tables, included in undo/redo snapshots. New tables are auto-created on
  existing databases via `Base.metadata.create_all(checkfirst=True)`.
- **Storage:** `create_subproject(project_id, name, description="")`
  (name required non-empty, project must exist) and
  `list_subprojects(project_id)` (creation order; the sequential number is
  derived from the list position). `create_subproject` is registered in
  `UndoableStorage.MUTATING_METHODS`.
- **Detail view:** the project detail screen shows the project's subprojects
  in a read-only tree above the line-items tree (columns "No.", "Name",
  "Description"), numbered `01`, `02`, … in creation order (same two-digit
  style as line-item numbering; renumbers after deletions like line items).
  A new toolbar action "Add subproject" opens a panel on the right (like the
  line-item panel) with Name and Description fields; Save creates the
  subproject, validation errors appear in the panel.
- **i18n:** new msgids "Subprojects", "Add subproject", "No.",
  "Subproject name", and the validation field name "subproject name".

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: new requirement "Create and list subprojects in the
  project detail view" (numbered subproject list above the items tree,
  toolbar action opens the create panel with Name/Description).
- `sqlite-persistence`: new requirement "Persist subprojects" (`subprojects`
  table, cascade delete with the project, snapshots and versioning).

## Impact

- `src/pinke/models.py` (`Subproject`), `src/pinke/storage.py`
  (`SubprojectRow`, `create_subproject`, `list_subprojects`, `_to_subproject`,
  row-class order tuples, project relationship with cascade),
  `src/pinke/undo.py` (`MUTATING_METHODS`).
- `src/pinke/panels.py` (`SubprojectEditorPanel`: Name + Description
  `DescriptionField`, Save/Close), `src/pinke/project_detail.py`
  (subprojects tree above the items tree, "Add subproject" handler, panel
  wiring, refresh), `src/pinke/app.py` (toolbar action),
  `src/pinke/ui_helpers.py` (subproject description height setting keys),
  `src/pinke/i18n.py` (declared validation msgid).
- `src/pinke/locale/`: new msgids added (German translations).
- Tests: storage create/list/validation/cascade/snapshot, versioning history
  table, detail-view create flow + numbering + list refresh, i18n.
- Specs `project-management`, `sqlite-persistence` updated.
