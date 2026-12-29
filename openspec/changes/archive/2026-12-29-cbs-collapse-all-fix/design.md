# Design

## Context

`CbsEntriesScreen.collapse_all` passed
`{e.id for e in self._entries() if self._has_children(e.id)}` to
`CollapseTracker.collapse_all`, and `_has_children` called `self._entries()`
again per entry. Each `_entries()` call runs one database query and
converts all rows (~15 ms for 917 BKP entries), so the comprehension cost
O(n²) — measured ~16 s for the built-in template — blocking the UI before
`QTreeWidget.collapseAll()` even ran.

## Decision

Compute the parent-id set once from a single `_entries()` call and derive
the collapsible keys with a set membership test:

```python
entries = self._entries()
parent_ids = {e.parent_id for e in entries if e.parent_id is not None}
keys = {e.id for e in entries if e.id in parent_ids}
```

This is O(n) with one storage query (~15 ms total) and matches how the
overview and project detail derive their collapsible keys from one cached
row list. `CollapseTracker.collapse_all` itself is unchanged. The now
unused `_has_children` helper is removed.

## Non-applicable qt-ui-design sections

Not a visual design change — a responsiveness fix; no qt-ui-design sections
apply (no new widgets, no layout, no text expansion).
