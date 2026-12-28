# Proposal

## Why

The Add item action currently uses a new-folder icon even though it creates a line-item entry, while Add project uses a different document icon. A shared single-page symbol with a plus badge gives both creation actions a consistent document-oriented affordance and distinguishes them from browsing or opening existing entries.

## What Changes

- Use the same single white page icon with a plus badge for the Add project and Add item toolbar actions.
- Keep New folder, Duplicate, Copy, all other toolbar icons, action positions, tooltips, and creation behavior unchanged.
- Require the shared page-with-plus icon in the toolbar specification.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: the toolbar requirement and its project-list and project-detail scenarios gain the shared single-page-with-plus icon for Add project and Add item.

## Impact

- `src/pinke/ui_helpers.py`: icon construction for a single page with a plus badge.
- `src/pinke/app.py`: the Add project and Add item toolbar action definitions.
- `openspec/specs/app-shell/spec.md`: updated when this change is archived.
- Existing overview and project-detail tests provide functional regression coverage for both creation actions.
- No APIs, dependencies, stored data, or translations are affected.
