# Proposal

## Why

Projects currently live in one flat list. As the number of projects grows,
users cannot group them by client, department, or phase. The request: group
projects in hierarchical folders, edit folder properties (name, short
description) in a detail view analogous to the project detail panel, show
and hide folder contents, and provide toolbar actions to copy, cut, paste,
and duplicate folders and projects.

## What Changes

- New `Folder` domain model and a versioned `folders` table (name, short
  description, self-referencing `parent_id`); projects gain a nullable
  `folder_id` (NULL = top level). Existing databases migrate additively.
- The project overview becomes a native `QTreeWidget`: folders and projects
  form one hierarchy with native disclosure triangles; columns are Name,
  CBS, Total (folders leave CBS/Total empty). Clicking a folder row opens a
  new folder detail panel (name + multi-line short description, Save,
  Delete, close symbol) beside the existing project panel; only one panel
  shows at a time.
- Folder contents can be expanded and collapsed (native arrows plus
  Expand-all/Collapse-all toolbar buttons); the expansion state survives
  refreshes within the session.
- New toolbar actions on the overview: New folder, Copy, Cut, Paste,
  Duplicate (plus Expand all / Collapse all). A session clipboard holds the
  copied or cut element; Paste inserts it into the selected folder (or the
  selected project's folder, or the top level). Cut moves, Copy deep-copies
  (a folder copy includes subfolders, projects, and line items), Duplicate
  copies into the same parent. All mutations go through the recording
  storage facade, so every operation is undoable.
- Deleting a folder (confirmed) removes its subfolders; the projects inside
  move to the deleted folder's parent instead of being deleted.

## Capabilities

### New Capabilities

- `project-folders`: hierarchical folders for projects, folder detail
  panel, expand/collapse, copy/cut/paste/duplicate, folder deletion.

### Modified Capabilities

- `project-management`: the overview list becomes a tree (columns Name,
  CBS, Total); new projects are created inside the selected folder; the
  detail panel and panel-width requirements now reference the tree.

## Impact

- `src/pinke/models.py`: `Folder` dataclass, `Project.folder_id`.
- `src/pinke/storage.py`: `FolderRow`, `ProjectRow.folder_id`, folder CRUD,
  move/copy operations, snapshot/restore integration.
- `src/pinke/undo.py`: register the new mutating methods.
- `src/pinke/validation.py`: folder name/parent validation messages.
- `src/pinke/app.py`: overview tree, `FolderEditorPanel`, clipboard and
  toolbar actions, tree-aware sorting and column widths.
- `src/pinke/i18n.py` + `locale/de`: new msgids with German translations,
  pybabel extract/update/compile cycle.
- `tests/`: storage, undo, and UI tests; overview tests migrate from the
  table API to the tree API.
