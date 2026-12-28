# Proposal

## Why

The buffer/scroll change (`description-no-buffer-panel-scroll`, commit
e5a2c5f) was discarded via `git reset --hard HEAD~1`, but its call sites in
`panels.py`/`overview.py` (committed with the phases change) still referenced
`DescriptionField(with_buffer=...)` and `panel_scroll`, so the app crashed
at startup with a TypeError. The discard is kept: the leftover references are
removed so the tree is consistent again — description field with buffer pane
as before, no scroll area — while the project-phases feature stays.

## What Changes

- `panels.py`: project/folder description fields are built without the
  `with_buffer` argument again (buffer mode, `panel.splitter` alias restored).
- `overview.py`: `panel_container` is again the direct splitter child and the
  `PanelWidthController` target; show/hide use it; no `QScrollArea`.
- `tests/test_overview.py`: original description-height persist/drag tests
  restored (mouse-drag test uses a 1400x1400 window because the phases
  section needs room), width/geometry tests measure the container/panel again.
- `openspec/specs/project-management/spec.md`: the buffer/scroll sentences and
  the scrollbar scenario are removed from the subprojects requirement (they
  belonged to the discarded change); the phases requirement stays.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: the subprojects requirement no longer contains the
  buffer-pane/scrollbar clauses (discarded change).

## Impact

- `src/pinke/panels.py`, `src/pinke/overview.py`, `tests/test_overview.py`,
  `openspec/specs/project-management/spec.md`. Full suite: 428 passed; app
  starts without error (verified offscreen).
