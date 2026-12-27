# Design

## Context

Current state and motivation: see proposal.md. The refactoring is
behavior-preserving; the existing UI tests pin not only behavior but also
public attribute names (`screen.columns_button`, `panel.description_edit`,
`panel.shown`, `screen.column_widths`, ...), so every extraction keeps the
existing names.

Per the standing AGENTS.md rule, the project-local `qt-ui-design` skill was
considered. No rendered element changes: the extracted base classes create
widgets in the same order as today (close button first), so keyboard tab
order, focus, minimum target sizes (24x24 close button), and the
contrast-safe error token from `uistyle` are unchanged. All other skill
sections (typography scale, semantic color, motion, responsiveness, RTL,
embedded) are non-applicable — nothing on screen changes.

## Goals / Non-Goals

**Goals:**
- Remove the duplicated scaffolding listed in the proposal (panels,
  panel width, tree/sort setup, cell rendering, row reindexing, collapse
  tracking, confirm dialogs, manual-order key, IntegrityError mapping,
  snapshot/restore ordering, table-screen selection handling).
- Bring `ui_helpers.py` back under the ~500-line signal by splitting it
  along table/tree boundaries into `ui_tables.py` / `ui_trees.py` /
  `ui_helpers.py`.

**Non-Goals:**
- No behavior, layout, settings-key, or translation changes.
- No P3 items (`@requires_open` decorator, per-screen toolbar-action
  registration) — separate follow-up.
- No generic CRUD metaprogramming in `storage.py`; explicit methods with
  docstrings stay (traceability over line count, per AGENTS.md).

## Decisions

### 1. `EditorPanelBase` in `panels.py`

The three editor panels share: the `shown` signal, the close `QToolButton`
("×", autoRaise, 24x24 minimum), the error label from
`uistyle.make_error_label`, the Save/Delete `QPushButton` row with a
trailing stretch, the `creating` flag, `set_error()`, and `showEvent`
emitting `shown`. A base class owns all of it; the subclasses keep their
specific fields, `retranslate()`, `field_values()`, and show-methods. The
close button is created first in the base, preserving the current tab
order. *Alternative considered:* module-level factory functions for the
button row — rejected, because the `Signal` and the `showEvent` override
are class semantics, and inheritance keeps them explicit.

### 2. `PanelWidthController` (ui_helpers.py)

`overview.py` and `project_detail.py` each carry the identical block:
read the saved width (validated against the minimum), persist on
`splitterMoved`, and apply the pending width via a zero timer started
from the panel's `shown` signal and the screen's `showEvent` (deferred
because `setSizes` only scales proportionally before real geometry). The
only difference is the QSettings key. The controller takes
`(splitter, panel_container, settings, key, default, minimum)` and wires
itself; the screens keep constructing their splitter and just hand it over.
*Alternative considered:* a screen mixin — rejected; a small owned object
is easier to follow and to test than cross-class `self` plumbing.

### 3. `manual_order_key()` in `models.py`

The key `(position is None, position, name, id)` appears in
`storage._manual_siblings`, `storage._backfill_item_positions`,
`storage.delete_folder`, and `overview._manual_siblings`. Both modules
already import `models`, and the key is domain logic (manual order of
`Project`/`Folder`), so it gets a named function there. Call sites replace
the lambda with `manual_order_key(row)`.

### 4. `_commit_unique()` in `storage.py`

`create_template`, `rename_template`, `add_entry`, and `update_entry` wrap
`commit()` in the same `except IntegrityError: rollback(); raise
ValidationError(trf(pattern, **fields))`. The helper takes the message
pattern and fields, so each call site is one line.

### 5. `snapshot` / `restore` ordering as data

The three loops over row classes (delete child-first, insert parent-first,
update) become iterations over three module-level tuples
`DELETE_ORDER` / `INSERT_ORDER` / `UPDATE_ORDER` with the same classes in
the same order, with a comment stating why the order matters (foreign
keys: children before parents on delete, parents before children on
insert). Pure de-duplication of the control flow; the sets of rows are
unchanged.

### 6. `ConfiguredTree` base (ui_trees.py after the split)

`OverviewTree.__init__` and `ItemsTree.__init__` share the header setup
(`header_keys`, translated labels, per-column alignment, row selection,
single selection, no edit triggers, uniform row heights, no
stretch-last-section). A common base `_configure(headers, numeric_columns)`
holds it; `OverviewTree` adds the drag'n'drop machinery on top.
`retranslate_table` and `retranslate_tree` share one header helper
(labels + alignment) parameterized by the header view.

### 7. `SortController` base (ui_tables.py / ui_trees.py)

`TableSort` and `TreeSort` have identical `column` / `descending` state,
the same `_on_section_clicked` toggle, `clear()`, and the same
sort-indicator application. The base owns those; `TableSort.apply`
(row + id reordering) and `TreeSort.ordered` (sibling-group ordering with
folders first) remain the specialized operations.

### 8. `CollapseTracker` (ui_trees.py)

Both screens track a `_collapsed` set and wire
`itemCollapsed` / `itemExpanded` behind their `_syncing` guard, plus
`expand_all` / `collapse_all`. The tracker owns the set and the wiring; the
screens pass a key getter (folder id vs. CBS entry code) and their syncing
guard, so the two key types stay screen-specific.

### 9. `SelectableTableScreen` base (cbs_screens.py)

`CbsManagerScreen` and `CbsEntriesScreen` share the `_syncing` flag,
`_on_selection`, and the keep-selection block at the end of `refresh`
(reselect the stored id via `selectRow`, then re-apply side effects via
`select_row`). The base implements `refresh` around two template methods,
`_row_ids()` and `_build_rows()`; each screen keeps its actions.
`CbsEntriesScreen.select_row` uses `template.entry_by_id` instead of a
linear scan over the entries.

### 10. Module split and the dialog import cycle

`ui_helpers.py` (1274 lines, beyond the ~500-line signal in AGENTS.md, and
the area is changed anyway) splits into `ui_tables.py` (table factory,
alignment, row rendering, `SortController`/`TableSort`), `ui_trees.py`
(`ConfiguredTree`, `OverviewTree`/`ItemsTree`, `TreeSort`, cell rendering,
`CollapseTracker`, `kind_icon`), and `ui_columns.py` (column registries,
`ColumnWidths`, `ColumnConfig` — a further split so no module stays well
beyond ~500 lines); `ui_helpers.py` keeps icons, input widgets,
`confirm_yes_no`, `DescriptionField`, `PanelWidthController`, and the
constants. After the split, `ui_columns.py` (`ColumnConfig`) needs
`ColumnsDialog` from `dialogs.py`, while `dialogs.py` imports `make_table`
/ `make_line_edit` from the new modules — a module-level cycle. Resolution:
`ColumnConfig.open_dialog` imports `ColumnsDialog` function-locally (the
only use site). No re-export shims (AGENTS.md): all source files plus the
three test files get their imports updated to the new module names.

## Risks / Trade-offs

- [Risk] A moved/renamed attribute breaks UI tests → Mitigation: keep
  every public attribute and existing alias (`columns_button`,
  `column_widths`, `description_label`, ...); run the UI test modules
  after each step.
- [Risk] Import cycle `ui_tables` <-> `dialogs` → Mitigation:
  function-local import of `ColumnsDialog` in `open_dialog`; the full
  suite imports every module and would catch a cycle.
- [Risk] "Pure refactor" drifts behavior → Mitigation: there is no spec
  delta precisely because behavior must not change; one full suite run
  before the commit is the gate.
- [Risk] The split adds mechanical churn in 8 files → Mitigation: it is
  done last, after the extractions are green, and is verified by imports
  plus the targeted tests.

## Migration Plan

Single commit; no data or settings migration (all QSettings keys and the
database schema are untouched). Rollback is reverting the commit; the full
test suite run before committing is the gate.

## Open Questions

None blocking. (Whether to later do the P3 items is a separate decision and
a separate change.)
