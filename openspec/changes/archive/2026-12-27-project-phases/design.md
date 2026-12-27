# Design

## Context

Subprojects already provide the pattern: a per-project child entity with a
dense 0-based position, a Pos./Name tree with Add/Edit/Delete, drag'n'drop
reorder routed through the model, and a dialog. Phases mirror it exactly.

## Goals / Non-Goals

**Goals:** phases per project (id, position, name, description), created and
edited in the project detail view via the same table/buttons/dialog pattern
as subprojects. **Non-Goals:** no link between phases and line items or
CBS codes; no phases in create-project mode; no bulk operations.

## Decisions

1. **Storage:** `PhaseRow` on table `project_phases` mirrors `SubprojectRow`
   (FK cascade, name required via the shared `require_non_empty("phase
   name")`, description optional, nullable position). Registered in
   `DATA_ROW_CLASSES` and the DELETE/INSERT/UPDATE orders; position backfill
   on open mirrors `_backfill_subproject_positions`. CRUD + `reorder_phases`
   mirror the subproject methods; all four mutating names go into
   `MUTATING_METHODS` so they are undoable and versioned like the rest.
2. **UI:** the phases section in `ProjectEditorPanel` sits flush under the
   subprojects section (same no-gap layout): label "Project phases",
   `ReorderableTree(["Pos.", "Name"])` with ResizeToContents/Stretch, fixed
   60–90 px height, Add/Edit/Delete buttons. `ReorderableTree` already
   routes drops through the model with the root as parent, so no nesting or
   row loss; `_on_phases_reordered` renumbers immediately and records the
   pending id order, which `_save_panel` persists (after the subproject
   order) via `reorder_phases`. `PhaseDialog` mirrors `SubprojectDialog`
   (create/edit modes, validation, min 480x320). Double-click on a phase
   row = Edit. The section is hidden in create mode like the subprojects.
3. **Tests** mirror the subproject tests at every layer. Targeted runs:
   overview phase/subproject 22 passed, storage/undo/dialogs/i18n 153
   passed; full suite 427 passed.
