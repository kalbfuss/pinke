# Design

## Context

Both hierarchical trees keep their expansion state in a `_collapsed` set
(folder ids in `ProjectListScreen`, entry codes in `ProjectDetailScreen`),
maintained by `itemExpanded`/`itemCollapsed` signal handlers so it survives
refreshes within the session. The Expand-all and Collapse-all toolbar
actions are built generically in `MainWindow._toolbar_actions` (`app.py`)
as `(label, icon, handler)` tuples. The app-shell spec requires toolbar
actions as icons with tooltips; the existing expand/collapse icons are the
Unicode glyphs ⊞/⊟ rendered theme-independently by `make_glyph_icon`.

## Goals / Non-Goals

**Goals:**
- Selected-node Expand and Collapse plus Expand-to-level for both the
  overview folder tree and the project detail cost tree.
- Deterministic visible row sets and session-kept expansion state.
- Toolbar consistency: icons with tooltips, existing actions untouched.

**Non-Goals:**
- No persistence of expansion state across restarts (stays session-only).
- No collapse-to-level counterpart and no changes to the native disclosure
  triangles.
- No new settings or data-model changes.

## Decisions

1. **Level semantics.** Levels are 1-based with top-level rows as level 1.
   Expand-to-level N expands every node with level < N and collapses every
   node with level >= N, so exactly the rows up to level N are visible.
   Alternative considered: only expanding (never collapsing deeper nodes) —
   rejected because the result would then depend on the previous state and
   level 1 could not mean "top level only".
2. **Level picker.** A `QInputDialog.getInt` opened by a new
   "Expand to level…" toolbar action in `MainWindow` (controller
   coordination), with minimum 1, maximum = the tree's current maximum
   depth, and default 2. Alternative considered: a spinbox embedded in the
   toolbar — rejected because the toolbar is rebuilt on every tab switch
   and the app-shell spec wants icon actions, not embedded editors.
3. **Selected-node actions.** Each screen gets `expand_selected()` and
   `collapse_selected()` acting on `currentItem()` only when that item has
   children; otherwise they are no-ops. The existing signal handlers
   maintain `_collapsed`, so no extra state handling is needed.
   Alternative considered: an error label on invalid selections — rejected
   to keep the interaction quiet; there is simply nothing to expand.
4. **Expand-to-level implementation.** Each screen gets
   `expand_to_level(level)` that walks the items recursively under the
   `_syncing` guard, sets the expanded state, updates `_collapsed`
   explicitly, and reindexes the visible rows once; plus
   `max_tree_level()` for the dialog maximum. Alternative considered:
   rebuilding the tree from storage — rejected as an unnecessary storage
   roundtrip.
5. **Icons.** New glyphs ▸ (Expand), ▾ (Collapse), ⇊ (Expand to level…)
   rendered with `make_glyph_icon`, distinct from the existing ⊞/⊟ so all
   four actions stay distinguishable; labels serve as tooltips.
   Alternative considered: reusing ⊞/⊟ — rejected because identical icons
   for different actions confuse.
6. **Placement.** The three new actions sit directly after Collapse all in
   each relevant tab's action list; the existing action order is unchanged.

## Risks / Trade-offs

- [Glyph font support] Some platforms may lack ▸/▾/⇊ and render fallback
  boxes → Mitigation: these code points are covered by the default fonts on
  Windows, macOS, and Linux; the tooltip label always carries the meaning.
- [Signal side effects] `setExpanded` emits signals whose handlers reindex
  rows per call → Mitigation: `expand_to_level` runs under the `_syncing`
  guard and reindexes once; selected-node actions change a single node.
- [Modal dialog in tests] `QInputDialog.getInt` blocks → Mitigation: tests
  monkeypatch it, following the existing `fake_dialog_exec` pattern.

## Migration Plan

Not applicable: UI-only change with no data or settings migration; rollback
is the previous commit. Expansion state remains session-only as before.
