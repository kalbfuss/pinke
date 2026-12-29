# Proposal

## Why

The CBS templates action on the project overview currently uses a folder icon, which suggests opening a directory rather than opening a hierarchical template list. A hierarchical-list symbol makes the destination clearer without changing the action.

## What Changes

- Replace only the project-overview CBS templates toolbar icon with a platform-independent hierarchical-list/tree-list graphic.
- Preserve the action's label, tooltip, position, shortcut behavior, and open/focus behavior for the CBS overview tab.
- Update the app-shell toolbar requirement to describe the new icon.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: the project-overview toolbar scenario requires the hierarchical-list icon for CBS templates.

## Impact

- `src/pinke/ui_helpers.py`: add the reusable drawn hierarchical-list icon.
- `src/pinke/app.py`: use that icon for the existing `cbs_templates` action.
- `tests/test_main_window.py`: cover the changed action icon together with its existing navigation behavior.
- `openspec/specs/app-shell/spec.md`: updated when this change is archived.
- No APIs, dependencies, stored data, or translations are affected.
