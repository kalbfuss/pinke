# Proposal

## Why

The project detail panel (the editable panel right of the project overview
tree) is visibly backed with a darker gray than the rest of the window: its
content sits in a QScrollArea whose viewport auto-fills with the palette's
Window color (#efefef in the Fusion style), while the surrounding window
chrome and tab pages render in a lighter gray (#fbfbfb). The panel should
blend into the window like every other plain widget.

## What Changes

- `EditorPanelBase._assemble_layout` (the scaffolding of the project detail
  panel) disables auto-fill on the scroll area's viewport, so the panel no
  longer paints its own darker background and shows the same background as
  the rest of the window, in any style/theme.
- No color is hardcoded; the panel simply inherits the window background.
- Spec scenario added; no test change (the project rule forbids purely visual
  tests; verified by rendering on the host display instead).

## Capabilities

### Added Capabilities
- `project-management`: the detail panel SHALL use the same window
  background as the rest of the window.

## Impact

- `src/pinke/panels.py` (one line in `_assemble_layout`)
- `openspec/specs/project-management/spec.md`
