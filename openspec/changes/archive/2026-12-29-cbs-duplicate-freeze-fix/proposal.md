# Proposal

## Why

In the CBS template editor, the toolbar action "Duplicate" briefly freezes
the application when the selected entry has a large subtree: duplicating
chapter `2` of the built-in SIA BKP (324 entries) blocked the UI for ~53 s,
although the duplicate was created correctly. The freeze came from the
storage layer, not the UI: `_renumber_positions` reloaded every entry row
via `session.get` inside its loop (each call triggers an autoflush, and
each flush runs the versioning hook over the whole session), and
`copy_entry` flushed once per copied row.

## What Changes

- `storage._renumber_positions`: assign positions on the already-loaded row
  objects (dict by id) instead of `session.get` per row — zero reloads,
  no autoflush storm. This also speeds up move/indent/outdent, which call
  the same renumbering.
- `storage.copy_entry`: insert the whole subtree, flush once to assign the
  new ids, then remap the parent links — one flush instead of one per row.
- Spec: cbs-template-management — the "Clipboard operations on CBS entries"
  requirement gains that duplicate/copy/move of a large subtree responds
  immediately, with a scenario for a large subtree.
- Tests: regression tests in test_storage.py asserting `_renumber_positions`
  performs no per-row `session.get` and `copy_entry` loads each row at most
  once while still copying the whole subtree.

## Capabilities

### Modified Capabilities
- `cbs-template-management`: clipboard operations on CBS entries stay
  responsive on large subtrees.

## Impact

- `src/pinke/storage.py` (`_renumber_positions`, `copy_entry`)
- `openspec/specs/cbs-template-management/spec.md`
- `tests/test_storage.py`
