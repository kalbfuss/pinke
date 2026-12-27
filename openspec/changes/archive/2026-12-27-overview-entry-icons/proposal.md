# Proposal

## Why

In the project overview tree, folder rows and project rows look alike: both
show only a name in the Name column. Users cannot tell at a glance whether a
row is a folder (which can be expanded and contains other entries) or a
project (which opens a detail tab), which slows down navigation and makes
drag'n'drop targets harder to predict.

## What Changes

- Every row of the project overview tree gets a small icon in front of its
  name in the Name column: a folder icon for folder rows and a document icon
  for project rows, so the two entry kinds are visually distinct.
- The icons are the platform's native standard icons (Qt style standard
  icons), so they match the look and feel of the host OS on Windows, macOS,
  and Linux, adapt to light and dark themes automatically, and require no
  bundled image assets.
- Scope is limited to the overview tree rows; detail panels, tabs, dialogs,
  and the CBS screens are unchanged.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-management`: one ADDED requirement — distinguish folder and
  project rows in the overview tree by kind icons. (ADDED-only delta; no
  existing requirement text changes.)

## Impact

- `src/pinke/app.py`: kind icons set on the Name column of each overview
  tree item when the tree is rebuilt in `ProjectListScreen.refresh`.
- `tests/test_app.py`: tests that folder rows carry the folder icon and
  project rows the project icon, and that the two icons differ.
- No new user-visible texts, so no pybabel cycle is needed.
