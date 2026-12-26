# Design

## Context

`ColumnWidths` (previous change) makes headers interactive with a stretched
last section and persists non-last column widths. Two gaps: nothing stops a
drag from narrowing a column below readability, and the stretched last
column absorbs widening of other columns without any lower bound — it can
be squeezed to nothing. Verified against Qt 6.12: `sectionSizeHint` ignores
cell contents (header labels only), and a horizontal scrollbar appears
automatically once the sections' total width exceeds the viewport.

Interpretation of the request: widening a column keeps today's semantics —
only the last column yields space — but never below its content minimum;
once space runs out, the columns overflow past the window edge (scrollbar)
instead of undershooting. Direct drags clamp at each column's own minimum.

## Goals / Non-Goals

**Goals:** content-based minimum width per column; drags and automatic
layout never undershoot it; overflow with horizontal scrollbar instead;
minimums follow content and language changes.

**Non-Goals:** no proportional shrinking of all right-hand columns when
widening (only the last column yields space, as today); no retroactive
widening of user-set columns when content grows later; no change to
persistence keys or undo/redo.

## Decisions

### 1. Minimums computed manually from font metrics
`sectionSizeHint` ignores cell texts (verified), so minimums are measured
with the table's font metrics: translated header label plus every cell
text of the column, plus a small padding. Cached per table and
invalidated by model signals (`dataChanged`, `rowsInserted`,
`rowsRemoved`, `modelReset`) and `headerDataChanged` (retranslation),
recomputed lazily on next use.

### 2. Manual layout pass replaces `setStretchLastSection`
A `_relayout` pass sets the last column to
`max(content minimum, header width - sum(other columns))`. This yields
absorption (widening another column shrinks the last one) down to the
minimum, fill (extra space grows the last column), and overflow (total
width exceeds the viewport → automatic horizontal scrollbar) — without
fighting Qt's stretch behavior. The pass runs debounced after header
resizes (window resizes, scrollbar appearance) and after every non-last
section resize (drags).

### 3. Drag clamping
A non-last column dragged below its minimum is clamped back to the minimum
(sticky during the drag). The last column has no direct drag boundary; its
minimum is enforced by the layout pass.

### 4. Capture clamps at minimums; restore does not
The first-layout capture clamps every column at its content minimum (first
run honors content needs, overflowing if minimums exceed the width).
Restored saved widths are applied as saved — they were user choices; when
content grew since, a column may truncate until the user re-drags.
Existing widths are likewise not force-grown when content changes later;
minimums constrain drags and the automatic layout, and the last column
grows via the layout pass when its own minimum grows.

## Risks / Trade-offs

- [Risk] Minimum measurement cost for the 917-row CBS entry table →
  Mitigation: cached, recomputed once per content change, lazily.
- [Risk] Clamp-during-drag feels sticky → intended: the column stops at
  its minimum instead of truncating content.
- [Trade-off] Padding is a constant (12 px), not style-derived.
