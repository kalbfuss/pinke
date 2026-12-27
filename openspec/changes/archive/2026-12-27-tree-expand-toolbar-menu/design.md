# Design

## Context

Both tree screens (project overview in `pinke.overview.ProjectListScreen`,
project detail in `pinke.project_detail.ProjectDetailScreen`) already expose
`expand_all()`, `collapse_all()`, `expand_to_level(level)`, and
`max_tree_level()`. The main window builds one icon toolbar per active tab in
`MainWindow._rebuild_toolbar` from the `(label, icon, handler)` tuples of
`_toolbar_actions`; "Expand to level…" currently calls
`MainWindow._expand_to_level`, which opens a modal `QInputDialog.getInt`.

## Goals / Non-Goals

**Goals:**
- Remove the single-node Expand/Collapse tools from both toolbars.
- Turn "Expand to level…" into a toolbar menu button whose menu opens directly
  below the button and lists the tree's levels (Level 1 … max depth).
- Keep `expand_to_level(level)` semantics (and session persistence) unchanged.

**Non-Goals:**
- Changing Expand all / Collapse all, the collapse tracking, or the tree models.
- Adding keyboard shortcuts for the removed tools (none existed).

## Decisions

1. **Menu attached to the action, InstantPopup button.** The "Expand to
   level…" entry keeps its QAction in the toolbar; `action.setMenu(menu)` plus
   `QToolButton.InstantPopup` on the toolbar's button (`widgetForAction`) makes
   a click anywhere on the button open the menu directly below it — no modal
   dialog, no extra arrow-only hit area. Alternative considered: a separate
   QToolButton added via `addWidget` — rejected because it would drop out of
   `toolbar.actions()` and break the existing label-based tests and tooltips.
2. **Levels computed when the menu opens.** The menu is populated in
   `QMenu.aboutToShow` from `widget.max_tree_level()`, so it always reflects the
   current tree instead of the tree state at toolbar rebuild time. Each entry
   `Level {n}` calls `widget.expand_to_level(n)`.
3. **Menu entry labels via `trf("Level {level}", level=n)`.** Plain menu text,
   native keyboard navigation, no custom painting; the msgid is added to the
   gettext catalogs like every other user-visible string.
4. **Dead code removed with the tools.** `expand_selected`/`collapse_selected`
   on both screens and the `EXPAND_SELECTED_GLYPH`/`COLLAPSE_SELECTED_GLYPH`
   constants have no remaining callers once the toolbar entries are gone, so
   they are removed together with their tests.

## qt-ui-design considerations

Applied (desktop, pointer + keyboard): the level picker is a native QMenu, so
keyboard operability, focus handling, Escape-to-close, and minimum target
sizes come from the platform style for free; menu entries are plain text and
therefore tolerate 30–40 % translation expansion; level numbers are plain
integers (locale-aware formatting is already covered by `format_amount` for
amounts and is not needed for small ordinals). Not applicable: motion/animation
(native menu popup), typography scale and semantic color tokens (no custom
painting; the toolbar uses the existing glyph icons), embedded/MCU sections,
RTL-specific icon flipping (the ⇊ glyph is symmetric), and the AI-UX section.

## Risks / Trade-offs

- `aboutToShow` population means the menu is empty until first shown; tests
  emit `aboutToShow` (or show the menu) before inspecting entries.
- Removing Expand/Collapse leaves the disclosure triangles as the only way to
  toggle a single node — accepted by the request.
