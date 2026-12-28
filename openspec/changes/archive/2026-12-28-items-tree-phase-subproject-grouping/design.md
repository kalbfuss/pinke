# Design: items-tree-phase-subproject-grouping

## Approach
- `GroupHeaderBand` (new, in `ui_trees.py`): a thin widget placed above the
  items tree inside a tree container widget. It paints one labeled span per
  phase group, spanning the phase's subproject columns plus its "Total"
  column, aligned to the tree header's section geometry (synced on
  sectionResized/sectionMoved/horizontal scroll). Hidden when there are
  no phases.
- `ProjectDetailScreen`: the tree is wrapped in a `tree_container` (band on
  top, tree below) which replaces the tree in the splitter.
- Column layout in `_apply_group_columns`: after the 7 static columns,
  per phase (position order): one column per subproject (position order,
  header = subproject name), then a "Total" column for the phase; finally
  one "Grand total" column. With subprojects but no phases, a single
  unnamed group holds the subproject columns (band hidden); with neither,
  no group columns as before.
- Cell values: column (phase, subproject) = converted sum of the item's
  allocations with exactly that phase and subproject; the phase "Total"
  column = sum of all allocations of that phase (any subproject); the
  "Grand total" column = sum of all allocations (= the item's converted
  total). Items without stored allocations are treated as one unassigned
  allocation of their whole quantity (legacy fallback, as in the panel).
  Entry rows aggregate all group columns over their subtree.
- No new msgids: subproject/phase names are data; "Total" and "Grand total"
  already exist in the catalogs.

## Non-applicable qt-ui-design sections
Desktop app, existing design system (`pinke.uistyle`); the band reuses the
palette's Button/ButtonText colors, so contrast follows the system theme.
No new typographic roles; keyboard navigation is unaffected (the band is
not focusable). Recorded per AGENTS.md.
