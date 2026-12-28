# Design

## Context

The buffer/scroll change was split across two commits: the phases commit
carried the `panels.py`/`overview.py` call sites, the discarded commit carried
`ui_helpers.py` with the `with_buffer` parameter. Discarding only the latter
left dangling references (`TypeError: DescriptionField.__init__() got an
unexpected keyword argument 'with_buffer'`) at startup.

## Goals / Non-Goals

**Goals:** a consistent tree at the kept commit — phases feature intact,
description field with buffer pane as before the discarded change, no scroll
area; app starts cleanly; full suite green. **Non-Goals:** re-introducing the
buffer removal or the panel scroll area (the user chose to keep the discard).

## Decisions

1. Revert only the buffer/scroll-specific lines in `panels.py` (drop the
   `with_buffer=False` kwargs, restore the `splitter` aliases) and
   `overview.py` (bare `panel_container` in the splitter, width controller and
   show/hide on it, no `QScrollArea` import). `ui_helpers.py` is untouched —
   it already is the pre-change version after the reset.
2. Tests: restore the original persist/drag test bodies from the last good
   commit (the project mouse-drag test uses a 1400x1400 window because the
   phases section reduces the buffer's slack), width/geometry assertions
   back on `panel_container`/`panel.width()`.
3. Spec: drop the buffer/scroll sentences and scenario from the subprojects
   requirement; phases requirement unchanged. Targeted overview tests
   42 passed; full suite 428 passed; startup verified.
