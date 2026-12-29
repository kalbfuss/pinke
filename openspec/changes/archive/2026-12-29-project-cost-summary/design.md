# Design

## Context

See `proposal.md` for the motivation and `specs/` for the behavior contract. The current project detail screen already loads line items, allocations, CBS entries, phases, subprojects, and currencies, and converts each allocation independently with `Storage.convert_amount()`. Its private allocation helpers are the reference behavior for the new summary.

The target is the existing rectangular, resizable Qt Widgets desktop application on Windows, macOS, and Linux, with a 1280×800 default window and system DPI/font handling. The native Qt style, `uistyle` typographic roles, palette, and semantic colors remain the design system. Pivot dimensions and amounts are primary; the two switches are secondary controls above the table; Refresh is a contextual toolbar action. Assume ordinary desk viewing at about 60 cm, German/English locales, and keyboard plus mouse input. RTL and touch-specific behavior were not requested.

## Goals / Non-Goals

**Goals:**

- Keep pivot calculation and aggregation independent of Qt and storage writes.
- Reuse the existing allocation conversion, localized CBS titles, table/tree styling, grouped headers, and keyed column-width behavior.
- Make manual refresh explicit while keeping tab titles, translations, and stale-tab cleanup integrated with the main window.
- Verify computed values and interactive behavior with focused model and offscreen Qt tests.

**Non-Goals:**

- No schema migration, portability change, editing capability, automatic background refresh, pivot export, or new dependency.
- No changes to CBS type inheritance, line-item totals, exchange-rate rules, or existing phase-group collapse behavior.
- No animation, AI feature, embedded/MCU layout, new design system, or visual-only golden tests.

## Decisions

### Domain model and shared allocation arithmetic

Add small pure helpers to `models.py` for the existing legacy-allocation fallback and per-allocation local amount. Both `ProjectDetailScreen` and the new pivot builder will use them, with the existing storage converter supplied by the caller. This avoids two copies of the quantity/direct-cost rule while leaving `Storage.convert_amount()` as the single buy/sell conversion implementation.

Add `cost_summary.py` for a Qt-free pivot model. A refresh loads the project, template and entries, items, allocations, phases, subprojects, and primary currency through the existing storage APIs, then builds immutable base facts keyed by:

`(directly assigned entry type, top-level CBS identity, phase id, subproject id)` → unrounded converted amount.

The directly assigned entry is found by `LineItem.cbs_code`; its own `entry_type` is used without inheritance. A memoized parent walk finds its top-level ancestor, with a visited set for defensive cycle handling and the existing missing-parent-as-top-level convention. Unknown codes use a dedicated synthetic row identity. Items without allocation rows use one synthetic `(None, None)` allocation of their whole quantity.

Configured phases and subprojects retain storage order. The column builder forms their Cartesian product and adds synthetic `None` members when required for partial/wholly unassigned allocations or to keep a non-empty dimension visible when the other dimension has no configured members. If both dimensions are empty, only the grand total is shown unless unassigned amounts require a synthetic detail cell. No storage query is performed per pivot cell.

### Switches and totals

The base facts remain unchanged when either switch changes. A pure projection aggregates facts across cost type when that row level is hidden and across phase when that column level is hidden, so duplicate labels cannot produce ambiguous separate rows or columns. Unknown remains distinct from known CBS rows; synthetic unassigned members participate in the same aggregation rules.

Cost-type parent rows carry their own subtotals. Each visible phase has a `Total` column; the rightmost `Grand total` column carries row totals and the bottom `Grand total` row carries column totals. Calculate every total from base facts rather than adding visible subtotal cells, preventing double counting. Sum unrounded floats first and call `format_amount()` only in the view; zero/missing detail cells render as `-`, while total cells show their computed zero when applicable.

### Qt view and headers

Add `cost_summary_screen.py` with a read-only `ConfiguredTree`: cost-type rows are parents, top-level CBS rows are children, and a final grand-total row is present. Use localized entry labels and stable type keys in the model; translate only at presentation time. Numeric columns are right-aligned, text columns left-aligned, sorting remains off, and edit triggers remain disabled.

Reuse `GroupHeaderBand` above the tree for the phase level. Add an opt-out for its mouse toggles and `[-]/[+]` buttons, defaulting to the existing interactive behavior, so the summary has only the two requested switches and existing project-detail collapse behavior is unchanged. A `QTableWidget` with a custom two-row header was considered but rejected because it would duplicate tree and header machinery.

Place two unchecked-by-default `QCheckBox` controls above the table, labeled `Hide cost-type level` and `Hide phase level`. Text checkboxes were chosen over invented toolbar toggle icons: they are self-explanatory, keyboard accessible, and tolerate translation expansion. Toggling them reprojects cached base facts without reading or writing storage.

Use `ColumnWidths` with a per-project summary settings key and stable identities for CBS entries, phases, subprojects, synthetic groups, and totals. Add a small dynamic-key update method to `ui_columns.py` so changed pivot projections retain content minimums, user resizing, keyed persistence, full-width behavior, and horizontal overflow instead of falling back to positional widths. Switch states themselves are session state and are not persisted.

### Main-window coordination and refresh

Add `_summary_tabs: dict[int, ProjectCostSummaryScreen]` to `MainWindow`, plus `open_cost_summary()` and `close_cost_summary_tab()` coordination. Keep pivot logic out of `app.py`; it only wires registries, actions, and tab lifecycle.

- Overview and project-detail `ActionSpec` lists gain `Cost summary`; the overview handler resolves the selected project and uses the existing localized `Select a project first.` warning when none is selected.
- Opening focuses an existing summary or creates and initially computes one. Its tab title combines the localized `Cost summary` label with the current project name.
- The active summary toolbar gains `Refresh`; its handler reloads current storage data and preserves both checkbox states. General `refresh_views()` and exchange-rate refreshes update summary tab titles where needed but deliberately do not recompute summary amounts.
- `apply_language()` retranslates cached summary labels and tab titles without resetting switches or recomputing facts. `_close_stale_tabs()` and `close_tab()` include the summary registry; closing a detail tab leaves its summary independent, while deleting the project closes it.

Add palette-painted cost-summary grid and circular Refresh icons in `ui_helpers.py`. Custom painting avoids depending on desktop icon themes, consistently with the existing cross-platform icons.

### Localization and verification

Add all new source strings through `tr()`/`trf()` and refresh the gettext template/catalogs with the documented pybabel workflow, including German translations and compiled catalogs. Declare any variable-looked-up msgids in `i18n.py` as required.

Add focused `test_cost_summary.py` model tests and `test_cost_summary_screen.py` offscreen integration tests rather than enlarging already large screen test modules. Cover direct versus ancestor types, no inheritance, top-level mapping, mixed currencies and credits, direct costs, partial/unassigned and unknown data, legacy fallback, both switches, total reconciliation, zero display, read-only behavior, initial/open/reopen behavior, manual refresh, switch preservation, retranslation, and stale-tab closing. Retain the existing project-detail and group-header tests to prove shared behavior did not regress.

## Risks / Trade-offs

- [Amounts could be omitted or counted twice during projection] → Aggregate only from base facts and reconcile row, column, subgroup, and grand totals in tests.
- [Leaf and ancestor types could be confused] → Key facts by the direct entry's type and test differing parent/child types explicitly.
- [Summary and detail conversion could diverge] → Share the local-allocation helper and compare representative converted allocations with the existing detail behavior.
- [Manual refresh intentionally leaves stale amounts] → Make that behavior explicit in specs and tests; update titles/translations independently and provide a prominent Refresh action.
- [Dynamic two-level headers could break resizing or introduce unintended collapse] → Use stable column keys, a non-interactive band mode, and functional offscreen tests while retaining existing band defaults.
- [A large phase/subproject Cartesian product can be wide or slow] → Load data once, memoize ancestor walks, avoid per-cell queries, and use content minimums with horizontal scrolling; do not add threaded access to the SQLAlchemy session.
- [Float aggregation can expose rounding noise] → Preserve the application's existing float arithmetic, sum before formatting, and use tolerant numeric assertions.

## Migration Plan

No database or portable-file migration is required. Deploy the new modules and UI wiring with the normal application update; existing projects gain the summary without data changes. Roll back by reverting the application change, which leaves stored estimates untouched.

## UI Verification

**Applicable:**

- Verify keyboard order from the two switches to the read-only tree and toolbar Refresh, visible focus, and operation without a pointer; the phase band has no pointer-only function.
- Use system-derived `uistyle` fonts and palette/semantic roles, with text labels and total styling so color is never the sole carrier of meaning.
- Verify German/English retranslation, locale-aware amounts, 30–40% text expansion, large system fonts, narrow windows, and horizontal scrolling without clipped content.
- Test functional outcomes and stored/computed values offscreen, not geometry or appearance alone. Show and activate windows before focus assertions, following the existing Qt test pattern.

**Not applicable:** no animation, AI interaction, embedded/MCU constraints, new design system, touch-specific gesture, RTL requirement, or visual-only test is introduced. Desktop keyboard/mouse and existing native Qt accessibility behavior are sufficient for this change.
