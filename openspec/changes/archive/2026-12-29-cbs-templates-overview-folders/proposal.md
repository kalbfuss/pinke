# Proposal

## Why

The CBS templates overview is still a plain table (Template | Kind) with a
name input below it and only New/Rename/Open/Delete in the toolbar. Projects,
by contrast, are organized in a tree with folders, a detail panel on the
right, drag'n'drop, clipboard operations, and expand/collapse tools. CBS
templates should get the same organization and editing UX, and the "Kind"
column should become a real "Description" property of the template.

## What Changes

- Storage: `cbs_templates` gains `description`, `folder_id`, `position`;
  `folders` gains `kind` ("project"/"template") so project folders and
  template folders are separate hierarchies in the same table. Columns are
  added additively and auto-migrated. New template operations:
  `update_template` (name + description), `move_template` (into a template
  folder at an index), `copy_template` (deep copy incl. all entries, unique
  name "<name> (copy)"); folder operations take a `kind` and stay scoped to
  it (create/list/delete/move/copy, cycle checks, delete promotes contained
  templates to the parent). All new mutating methods are registered for undo.
- `cbs_screens.CbsManagerScreen` rewritten like `ProjectListScreen`: a tree of
  template folders and templates (columns Template | Description, header-click
  sorting, content-fitted widths), click opens a detail panel right of the
  tree (folder panel reused; new `CbsTemplateEditorPanel` with name +
  description + Save/Delete), double-click opens the editor tab, drag'n'drop
  reordering/into folders, clipboard (Copy/Cut/Paste/Duplicate), Expand all /
  Collapse all / Expand to level…, collapse state kept per session.
- Toolbar on the CBS overview tab mirrors the project overview: Add template,
  New folder, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all,
  Expand to level… (same shortcuts as the project overview). New/Rename/Open
  leave the toolbar: creation/renaming happen in the detail panel, opening
  via double-click. Deleting a template or folder asks for confirmation, like
  projects. The "Kind" column is replaced by "Description".
- Specs: cbs-template-management (list/rename/actions/folders/clipboard),
  app-shell (CBS overview toolbar), sqlite-persistence (new columns).
- Tests: reworked manager tests (tree, panel, folders, clipboard, dnd),
  storage tests (description, folder scoping, move/copy template), main-window
  toolbar assertions.
- i18n: new msgids ("Add template", delete-confirmation texts, …) with German
  translations.

## Capabilities

### Modified Capabilities
- `cbs-template-management`: templates organized in folders in a tree with a
  detail panel; Description instead of Kind; project-overview toolbar.
- `app-shell`: CBS overview toolbar mirrors the project overview.
- `sqlite-persistence`: schema extension for template folders/descriptions.

## Impact

- `src/pinke/storage.py`, `src/pinke/cbs.py`, `src/pinke/models.py`, `src/pinke/undo.py`
- `src/pinke/cbs_screens.py`, `src/pinke/panels.py`, `src/pinke/app.py`
- `openspec/specs/{cbs-template-management,app-shell,sqlite-persistence}/spec.md`
- `src/pinke/locale/` (pot, de catalog, mo)
- `tests/test_cbs_screens.py`, `tests/test_storage.py`, `tests/test_main_window.py`, `tests/test_overview.py` (if folder API changes)
