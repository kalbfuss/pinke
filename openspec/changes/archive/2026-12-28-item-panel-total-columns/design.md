# Design

## Context

The line-item panel (`LineItemPanel` in `src/pinke/panels.py`) edits one line
item and shows its allocation rows in `alloc_table` with two computed columns:
`TOTAL_LOCAL_COL` ("Total in local currency") and `TOTAL_DEFAULT_COL`
("Total", project currency). Today both are always visible. The items tree
(`ITEM_COLUMNS` in `src/pinke/ui_columns.py`) has a static column with the
same "Total in local currency" header msgid. Line items carry `use_unit`
(unit of measure used vs. direct costs) and `currency_code` (None = project
currency).

## Goals / Non-Goals

**Goals:** state-dependent total columns in the panel's cost table (hide the
local column for direct costs, hide/show the project-currency column by
currency mismatch, label the single remaining column "Total"), and rename
the "Total in local currency" msgid to "Local total" consistently.

**Non-Goals:** changing the computed values themselves, changing the
items-tree column set or its user-configurable visibility, changing the
"Grand total" column.

## Decisions

- The visibility/label logic lives in `LineItemPanel._apply_alloc_headers`
  (panels.py), which already recomputes the quantity header on unit toggles and
  is called from `retranslate`, `_on_use_unit_toggled`, and `update_totals`;
  `update_totals` runs on every relevant state change (show_new/show_item,
  currency combo, unit toggle, row edits), so hooking the column update
  there keeps the table in sync without new signal wiring.
- "Same currency" means the panel's selected currency code equals the
  project's primary currency (falling back to the storage default), matching
  how `update_totals` already resolves the item currency.
- Column hiding uses `QTableWidget.setColumnHidden`; cells keep being computed
  so showing a column again needs no recompute.
- The msgid rename is global ("Total in local currency" -> "Local total") in
  panels.py, ui_columns.py, the `_declare_variable_msgids` list in i18n.py, and
  the locale catalogs; German msgstr for "Local total" is "Lokalsumme".
- qt-ui-design: labels go through `tr()` (locale-aware, text expansion is fine
  in a header cell); hiding a column is functional state reduction, not
  decoration; no new colors/typography introduced.

## Risks / Trade-offs

- Tests asserting the old header text or always-visible columns must be
  updated; new tests assert the full visibility/label matrix together with
  the computed cell values (functional assertions, per the no-pure-visual
  convention in AGENTS.md).
- The items-tree column keeps its user-configurable visibility; only its
  label changes.
