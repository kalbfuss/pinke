# Design

## Context

The overview screen lays out table and panel in a QHBoxLayout with the
panel at a fixed 320 px (`project-panel-beside-table`). The description
height is already user-draggable and persisted via the panel's internal
vertical splitter (same change); this request adds the panel width and asks
again for the description height, which is verified as already implemented
— its splitter handle merely gets easier to grab. Per the standing
AGENTS.md rule the `qt-ui-design` skill was considered: a native
`QSplitter` follows Jakob's Law/affordance (users know splitter handles),
the 240 px minimum matches the skill's minimum layout width, and explicit
handle widths improve hit targets. Non-applicable skill sections (QML,
embedded, AI, motion) are unchanged from `qt-ui-design-compliance`.

Prototypes (offscreen) verified: a horizontal QSplitter gives all width to
the table while the panel is hidden, remembers the panel width across
hide/show cycles, and clamps drags at the panel's minimum width.

## Decisions

### Horizontal splitter instead of the fixed-width HBox row

- `ProjectListScreen` wraps table and panel in a `QSplitter(
  Qt.Horizontal)`: stretch factors (1, 0) so window growth goes to the
  table, `setChildrenCollapsible(False)` so neither pane can collapse, and
  an explicit `setHandleWidth(6)` for grabbability.
- The panel loses `setFixedWidth(320)` and gets
  `setMinimumWidth(240)` (`PANEL_MINIMUM_WIDTH`, the skill's minimum
  layout width). Default width when never adjusted: 320 px
  (`DEFAULT_PANEL_WIDTH`), preserving the current look.

### Width persistence

- `splitterMoved` (fires only on user drags) saves `panel.width()` under
  the QSettings key `projectPanel/width` (`PANEL_WIDTH_SETTING_KEY`).
  Nothing is saved unless the user adjusted the width.
- Restore: the saved width (or the 320 px default) is held as pending and
  applied once via a zero timer started by the panel's new `shown` signal
  (emitted from its `showEvent`) and by the screen's own `showEvent` —
  the same deferred pattern as the description-height restore, because
  `setSizes` before the splitter has its real geometry only scales
  proportionally. The apply is guarded by `panel.isVisible()`; the
  splitter itself remembers the width across hide/show cycles within a
  session (verified), so the pending apply clears after the first success.
- The apply computes `setSizes([total - handleWidth - width, width])` so
  the panel reopens at exactly the saved width.

### Description height (second part of the request)

Already implemented and persisted in `project-panel-beside-table`
(vertical splitter + `projectPanel/descriptionHeight`); the full suite
covers it (`test_description_height_persists_across_restarts`). This
change only sets an explicit 6 px handle width on the vertical splitter so
the drag target is easy to hit with the mouse.

## Consequences

- The panel width is no longer fixed; tests that relied on 320 px use
  relative assertions or the new default-width test.
- New tests: width persistence across two MainWindow instances, default
  width on first open, minimum width clamping.
