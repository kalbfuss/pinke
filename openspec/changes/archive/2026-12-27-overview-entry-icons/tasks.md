# Tasks

## 1. Implementation (src/pinke/app.py)

- [x] 1.1 Add a module-level `kind_icon(kind)` helper returning the Qt
  standard icon for an overview entry kind (`SP_DirIcon` for "folder",
  `SP_FileIcon` for "project"), with a full docstring.
- [x] 1.2 Set the kind icon on column 0 of every item built in
  `ProjectListScreen.refresh` (`item.setIcon(0, kind_icon(kind))`).

## 2. Tests (tests/test_app.py)

- [x] 2.1 `kind_icon` returns non-null, mutually distinct icons for
  "folder" and "project" (pixmap comparison).
- [x] 2.2 After building an overview tree with a folder and a project, the
  folder row's Name-column icon matches the folder standard icon and the
  project row's matches the project standard icon; both non-null.
- [x] 2.3 Icons are present again after a refresh (rebuild) of the tree.

## 3. Verification and workflow

- [x] 3.1 Targeted tests for the new tests, then exactly one full suite run
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest -q`).
- [x] 3.2 `openspec validate --strict overview-entry-icons`, archive
  (ADDED-only delta: `openspec archive -y` syncs and archives in one step),
  and exactly one git commit at the end referencing the change name.
