# Design

## Context

Duplicating a large subtree (measured: chapter `2` of the built-in BKP,
324 entries) froze the UI for ~53 s. Profiling showed the time went into
SQLAlchemy flushes, not into Python logic:

- `_renumber_positions` looped over all entry rows and called
  `session.get(CbsEntryRow, entry.id)` per row. Every `session.get` on a
  session with pending changes triggers an autoflush, and every flush runs
  the sqlalchemy_history `before_flush` hook over the whole session —
  O(n) flushes x O(session) each = O(n^2), tens of seconds for ~1200 rows.
- `copy_entry` called `session.flush()` after every inserted row to learn
  its id for the parent remapping, adding another O(subtree) flushes.

## Decision

- `_renumber_positions`: the initial `select` already returns the row
  objects; build `by_id = {row.id: row}` once and set `position` on those
  objects directly. No reload, no autoflush storm. Callers (move/indent/
  outdent/move_entry_to/copy_entry) get the same speedup for free.
- `copy_entry`: add all subtree rows with `parent_id=None`, flush once to
  assign ids, build the old->new id map, then set each copy's `parent_id`
  (root -> requested parent, others -> mapped copy parent) and commit once.
  One flush instead of one per row; the extra commit flush is unchanged.

`_backfill_positions` (startup migration) keeps its per-row `session.get`
only for rows with NULL position on a clean session — not a hot path.

## Non-applicable qt-ui-design sections

Not a visual design change — a responsiveness fix in the storage layer; no
qt-ui-design sections apply.
