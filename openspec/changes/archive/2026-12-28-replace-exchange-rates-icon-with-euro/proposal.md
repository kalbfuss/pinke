# Proposal

## Why

The Exchange rates action on project detail tabs currently uses the generic currency sign (¤), which is an ambiguous visual cue among the toolbar glyphs. The euro sign (€) provides the requested, more recognizable symbol without changing the action's function.

## What Changes

- Replace only the Exchange rates toolbar action's glyph with the euro sign (Unicode U+20AC).
- Preserve the existing Exchange rates tooltip, toolbar placement, modal dialog, and exchange-rate editing behavior.
- Require the euro-sign icon in the project-detail toolbar specification.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: the toolbar requirement gains the euro-sign icon for the Exchange rates action on project detail tabs.

## Impact

- `src/pinke/app.py`: the glyph constant used by the Exchange rates toolbar action.
- `openspec/specs/app-shell/spec.md`: updated when this change is archived.
- Existing exchange-rate tests provide functional regression coverage for the unchanged dialog action.
- No APIs, dependencies, stored data, or translations are affected.
