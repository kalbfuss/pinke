# Design

## Context

`_on_subprojects_reordered` only collected the row ids into
`_pending_order` (stored on Save). The "No." column kept the number each row
had when the panel was built, so after a drag the list showed e.g.
"02", "03", "01" until Save reloaded the panel.

## Goals / Non-Goals

**Goals:** immediately after a drag'n'drop reorder, the displayed position
numbers match the new list order ("01", "02", …). The stored positions
still change only when the panel's Save is pressed.

**Non-Goals:** no change to when storage is written, no change to the
Add/Delete flows.

## Decisions

1. Renumber inside `_on_subprojects_reordered` in the same loop that
   collects the pending id order: `item.setText(0, f"{index + 1:02d}")`.
   One pass, no extra signal, idempotent.
2. Tests: `_drag_reorder` (which emits `reordered`) and the fabricated-drop
   regression test now assert `["01", "02", …]` right after the move, plus
   the persisted order after Save. Targeted subproject tests 8 passed, full
   suite 403 passed.
