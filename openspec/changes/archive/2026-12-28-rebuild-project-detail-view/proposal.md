# Proposal

## Why

The project detail view (`ProjectEditorPanel`, shown right of the overview
tree) grew through several incremental changes. The user wants it removed
and rebuilt from scratch with an explicit, complete structure: form fields,
adjustable short-description editor, the two list sections (subprojects,
project phases), and Save/Delete last — with the width persisted, an
optional vertical scrollbar, and a close button top-right.

## What Changes

- **`ProjectEditorPanel` deleted and rebuilt** (`panels.py`): the class is
  replaced by a fresh implementation built from small, focused builder
  methods (form, description editor, list sections, assembly into the scroll
  area). The external contract used by `overview.py` and the tests
  (attribute and method names) is unchanged.
- Structure per the requirements: close button top-right; Name, Folder,
  CBS template, Currency, Sponsor, Project manager, Location; the
  push-mode short-description editor (mouse-adjustable, persisted height,
  visible drag grip) flush followed by the Subprojects section (label, gap,
  Pos./Name tree, Add/Edit/Delete), a normal gap, the Project phases section
  (same structure), then the error label and Save/Delete; all content in a
  vertical scroll area (horizontal scrollbar off); Pos. column fitted to
  its two-digit content, Name column stretching; changes (including the
  subproject/phase order) are stored only on Save.
- Width adjustment and persistence stay in the overview's
  `PanelWidthController`; dialogs and delete confirmations stay in
  `overview.py` and `dialogs.py`.
- **Tests:** the existing panel tests keep passing unchanged (the contract is
  identical); add a structure test that walks the rebuilt content layout.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: the project detail view is rebuilt from scratch
  with the specified structure (element order, list sections, scroll area,
  persisted width/height, close button, Save-last semantics).

## Impact

- `src/pinke/panels.py` (class replaced), `tests/test_overview.py` (one
  structure test added; existing tests unchanged).
