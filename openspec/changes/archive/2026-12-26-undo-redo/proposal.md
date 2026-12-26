# Proposal

## Why

Users currently cannot reverse a mistaken data change: deleting a project,
a line item, or a CBS entry is final, and a wrong edit must be retyped by
hand. A universal undo/redo makes every data change reversible and is a
standard expectation for desktop applications.

## What Changes

- Every data change made through the UI (projects, line items, CBS
  templates, CBS entries — create, update, delete, reorder, re-parent)
  becomes undoable and redoable in LIFO order within the running session.
- The Preferences dialog gains a numeric setting for the maximum number of
  undo steps (persisted per user, default 50; 0 disables the history).
- The toolbar shows Undo and Redo buttons on every tab, enabled exactly
  when a step is available, with the standard keyboard shortcuts
  (Ctrl+Z, Ctrl+Shift+Z, Ctrl+Y).

## Capabilities

### New Capabilities

- `undo-redo`: universal, session-scoped undo/redo of all data changes with
  a configurable history depth and toolbar access.

### Modified Capabilities

None. Existing capabilities keep their behavior; the new texts are covered
by the existing "Translate all user-visible texts" requirement.
