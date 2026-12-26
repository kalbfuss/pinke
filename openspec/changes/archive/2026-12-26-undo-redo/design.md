# Design

## Context

All UI mutations flow through `MainWindow.storage` (a `Storage` instance):
the screens hold `self.storage = window.storage`, and the creation dialogs
receive the same object, so projects, line items, templates, and entries
are all mutated through that one access point. `Storage` commits each
mutation independently and validates before mutating (failures raise
`ValidationError` after a rollback, leaving the data unchanged). Some
mutations are deliberate no-ops (moving an entry at the edge of its
sibling group, indenting the first sibling). sqlalchemy-history versions
every ORM change; a previous change deliberately chose the subquery
strategy because the built-in template carries 917 entries.

## Goals / Non-Goals

**Goals:**
- Universal undo/redo: every present and future UI data mutation is
  recorded without per-operation inverse logic.
- Exact restores: undoing a delete restores dependent rows and parent
  links, with stable row ids.
- Undo/redo operations themselves stay versioned by sqlalchemy-history.
- Configurable history depth, persisted in QSettings; toolbar buttons on
  every tab plus standard shortcuts.

**Non-Goals:**
- No persistence of the undo history across restarts (session-scoped,
  in-memory).
- No undo of non-database state: language/preferences changes, window
  geometry, selection, and open tabs are not undoable.
- No undo UI beyond buttons, shortcuts, and the Preferences setting (no
  history list, no multi-level undo menu).

## Decisions

### 1. Snapshot/diff restore instead of per-command inverses
`Storage` gains `snapshot()` (all rows of the four data tables as plain
column dicts keyed by table and id) and `restore(state)`. Restore computes
the diff between the current state and the target state and applies only
the differences — deletes child-first, inserts parent-first, then column
updates — through the ORM, so sqlalchemy-history versions exactly the
changed rows. Alternatives considered:
- *Command pattern with hand-written inverses*: fragile for indent/outdent
  (not exact inverses) and add-entry-with-children; every future operation
  would need its own inverse.
- *Full wipe + re-insert on restore*: correct but versions ~1000 rows per
  undo, exploding the history tables the previous change worked to keep
  lean.

### 2. A recording storage facade for universality
`UndoableStorage` (new module `pinke/undo.py`) wraps the `Storage`
instance that `MainWindow.storage` holds. Reads and non-mutating methods
delegate unchanged; the mutating methods (named in a `MUTATING_METHODS`
set) snapshot before and after the call and push the before-state onto the
stack only when the state actually changed. Failed validations propagate
without recording; no-op successes compare equal and are not recorded.
Because screens and dialogs already share `window.storage`, no call site
changes are needed — present and future mutations through that object are
recorded automatically. New mutating `Storage` methods must be registered
in `MUTATING_METHODS` (noted in the class docstring).

### 3. Stack semantics
`UndoStack` (pure Python, no Qt) holds `past` and `future` snapshot lists.
`push(before)` appends to `past`, clears `future`, and trims `past` to
`max_steps` (oldest first). `undo(current)` moves `current` to `future`
and returns the popped `past` state; `redo(current)` is the mirror.
`set_max_steps` trims both lists. The stack lives in `MainWindow`;
`MainWindow.undo()`/`redo()` snapshot the current state, pop the target,
call `storage.restore(target)` (which delegates past the facade and is
therefore never recorded), then refresh all open views and close tabs
whose project or template no longer exists.

### 4. Preferences and toolbar
`PreferencesDialog` gains a `QSpinBox` (0–999, default 50) bound to the
QSettings key `undo/max_steps`; accepting persists it like the language
choice, and `MainWindow` applies the new limit to the stack immediately.
Undo/Redo `QAction`s are created once, added to the toolbar after a
separator on every `_build_toolbar()` rebuild, retexted in `retranslate`,
and enabled/disabled from the stack state after every recorded change and
every undo/redo. Shortcuts: Ctrl+Z, Ctrl+Shift+Z, and Ctrl+Y.

## Risks / Trade-offs

- [Risk] A future mutating `Storage` method missing from
  `MUTATING_METHODS` is not recorded → Mitigation: docstring note plus a
  test that the set matches the intended mutation list.
- [Risk] Snapshot overhead on every mutation (two reads of ~1000 rows) →
  Mitigation: Core selects, a few milliseconds each; measured in tests.
- [Trade-off] Restore rewrites rows with explicit ids; SQLite may reuse
  freed ids for later inserts (pre-existing behavior, unchanged).
- [Trade-off] Undo history is session-scoped; a restart clears it.
