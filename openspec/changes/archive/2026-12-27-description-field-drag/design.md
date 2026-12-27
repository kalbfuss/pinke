# Design

## Context

The detail panel (`ProjectEditorPanel`) lays out its input form and the
short description field in a vertical `QSplitter` `[form][description]`
with stretch factors (0, 1); the handle between them was meant to adjust
the description field's height (`project-panel-beside-table`,
`project-panel-width`). Real-mouse simulation (QTest mouse events sent
directly to the handle widget, offscreen platform) on the current code
shows why dragging does not work:

- The form pane rests exactly at its minimum height (152 px = its size
  hint; `QLineEdit` rows cannot shrink vertically). The handle therefore
  has zero gradual range toward the form: the field cannot grow by
  dragging up.
- `QSplitter.childrenCollapsible` defaults to true. Dragging past the
  form's minimum collapses the form pane to 0 (verified: an upward drag
  moved the form from 152 px to 0 and made all input fields vanish; the
  description field jumped by the full 152 px). The field height thus
  never changes gradually — it jumps by whole panes or not at all.
- On smaller windows the description pane can start at its own minimum
  (90 px), which leaves the handle entirely inert.

Per the standing AGENTS.md rule the `qt-ui-design` skill was considered:
the fix keeps the native `QSplitter` affordance (Jakob's Law — users know
splitter handles), gives the handle an explicit 6 px hit target, and
guarantees a visible, gradual response to dragging (feedback). The
non-applicable skill sections (QML, embedded, AI, motion) are unchanged
from `qt-ui-design-compliance`.

A real-mouse prototype of the fix design (offscreen) verified: initial
distribution gives the field its size hint (212 px) and the buffer the
rest; dragging down grows the field gradually (+100 px drag -> +100 px
field), dragging up shrinks it gradually, an extreme upward drag stops at
the field's minimum (90 px) without collapsing anything, and an extreme
downward drag grows the field until the buffer reaches 0 while the form
stays untouched.

## Decisions

### Form fixed on top, splitter = [description][buffer]

- The input form moves out of the splitter into a fixed area directly
  above it (plain widget in the panel's `QVBoxLayout`). It can no longer
  block or collapse during a drag.
- The vertical splitter gets two panes: the description widget (index 0)
  and a new empty `buffer_widget` (index 1) below it. Stretch factors
  (0, 1) so the buffer absorbs window growth; the field keeps its size.
- The handle sits at the description field's **bottom edge**: dragging
  down grows the field against the buffer, dragging up shrinks it. Both
  directions are gradual because the buffer starts with real height and
  the field starts above its minimum.
- `setChildrenCollapsible(False)`: no pane collapses to 0; extreme drags
  clamp at the field's minimum height (the `QPlainTextEdit` minimum).
- Handle width stays the explicit 6 px (`SPLITTER_HANDLE_WIDTH`).

### Persistence (unchanged key, new pane index, new default)

- The QSettings key `projectPanel/descriptionHeight`
  (`DESCRIPTION_HEIGHT_SETTING_KEY`) is unchanged, so heights saved with
  the old layout stay valid.
- The description pane is now splitter index 0: `_on_splitter_moved` saves
  `splitter.widget(0).height()`, and `_apply_pending_description_height`
  applies `setSizes([height, max(0, total - height)])`.
- New `DEFAULT_DESCRIPTION_HEIGHT = 320`: when the user never adjusted the
  height, the pending apply uses 320 px (same deferred zero-timer pattern
  as the panel width), preserving the field's previous visual weight and
  guaranteeing buffer room in both directions even on small windows.

## Consequences

- The form can no longer be collapsed by dragging (it is outside the
  splitter); the only draggable boundary is the field's bottom edge.
- The buffer pane is invisible empty space below the field; when the field
  is dragged to fill the panel, the buffer shrinks to 0.
- Tests that addressed the description pane as `splitter.widget(1)` must
  use `widget(0)` and the reversed `setSizes` order.
- No storage, model, or spec changes; this is UI state handling only.
