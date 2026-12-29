# Proposal

## Why

Project costs can currently be inspected in the line-item hierarchy, but users cannot compare them simultaneously by cost type, top-level CBS element, phase, and subproject. A dedicated pivot summary will make those distributions and their totals visible without changing the underlying estimate.

## What Changes

- Add a read-only project cost summary in a new tab, opened from both the project overview and project detail toolbars.
- Pivot rows use the type of each line item's directly assigned CBS entry as the first level and that entry's top-level CBS ancestor as the second level; types are not inherited from ancestors.
- Pivot columns use project phases as the first level and subprojects as the second level.
- Cells contain allocated costs converted individually into the project's primary currency, using quantity × unit price for unit-based items and the entered amount for direct-cost items.
- Add independent switches that hide the cost-type row level or phase column level. The remaining level moves up and amounts are aggregated across the hidden level.
- Preserve incomplete and legacy data through localized `Not assigned` groups and an `Unknown` row for unresolvable CBS codes instead of dropping amounts.
- Provide group subtotals, row and column totals, and a grand total, plus a theme-independent Refresh toolbar icon that recomputes the summary from current stored data on demand.

## Capabilities

### New Capabilities

- `project-cost-summary`: pivot dimensions, allocated-cost calculations, incomplete-data handling, level switches, and summary totals.

### Modified Capabilities

- `app-shell`: opening and focusing summary tabs from project views, contextual toolbar actions, manual refresh, and summary-tab lifecycle integration.

## Impact

- Add a focused pivot-building module and a Qt summary screen; integrate them with `MainWindow` tab and toolbar registries.
- Share the existing per-allocation amount/conversion rule with the project detail view so both displays remain consistent.
- Reuse existing table/tree, grouping, icon, style, and localization building blocks where suitable.
- Add English/German strings and focused model and offscreen Qt tests.
- No database schema, portability format, new dependency, or line-item editing behavior changes are proposed.
