# Tasks

## 1. Storage snapshot and restore

- [x] 1.1 Add `DatabaseState` and `Storage.snapshot()` (all rows of the four data tables as plain column dicts keyed by table and id, via Core selects) and `Storage.restore(state)` (diff-based: deletes child-first, inserts parent-first with explicit ids, then column updates; all through the ORM so sqlalchemy-history versions the changed rows) to `src/pinke/storage.py`.

## 2. Undo stack and recording facade

- [x] 2.1 Create `src/pinke/undo.py` with `UndoStack` (past/future snapshot lists, push/undo/redo, max-steps trimming, 0 disables), `UndoableStorage` (delegating facade that records state-changing calls of the methods named in `MUTATING_METHODS`), and the constants `UNDO_STEPS_SETTING_KEY` and `DEFAULT_MAX_UNDO_STEPS`.

## 3. Main window integration

- [x] 3.1 Wire the facade into `MainWindow` (`self.storage` becomes the `UndoableStorage`), add `undo()`/`redo()` with view refresh and stale-tab cleanup, create the Undo/Redo actions once (icons, Ctrl+Z / Ctrl+Shift+Z / Ctrl+Y), add them to every toolbar rebuild, retext them in `retranslate`, and enable/disable them from the stack state; apply the persisted step limit on startup and after the Preferences dialog.

## 4. Preferences dialog and translations

- [x] 4.1 Add the "Maximum undo steps" spin box (0–999) to `PreferencesDialog`, persisted on accept like the language choice.
- [x] 4.2 Run the pybabel extract/update cycle, fill the German msgstrs for the new texts ("Undo", "Redo", "Maximum undo steps"), and recompile both domains.

## 5. Tests

- [x] 5.1 New `tests/test_undo.py`: stack semantics (LIFO, redo clearing, trimming, zero limit), facade recording (change recorded, no-op and failed validation not recorded), and snapshot/restore round-trips (project with line items, template with entries, entry with children and parent links, stable ids).
- [x] 5.2 Extend `tests/test_storage.py` (snapshot/restore diff behavior), `tests/test_app.py` (toolbar buttons on every tab, enabled states, undo/redo through the UI, stale tab closes, step limit applied), and `tests/test_dialogs.py` (spin box default, persistence, German label).

## 6. Integration check and workflow

- [x] 6.1 Run targeted tests during implementation, then the full suite once as a background process while syncing specs and archiving; run `openspec validate undo-redo --strict` and `openspec validate --specs`.
- [x] 6.2 Sync the delta (new `undo-redo` capability, ADDED only — try `openspec archive -y undo-redo` first), archive the change, and make exactly one git commit at the very end referencing the change name.
