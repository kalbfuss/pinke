# Design

## Context

The line-item tree (`project-items` columns) currently has the labels
"Total" (item-currency total, index 5) and "Total in default currency"
(converted total, index 7); both are visible by default together with Qty and
Unit price. The exchange-rate table lives in a dedicated tab screen
(`exchange_rates.py`, opened via the "Exchange rates" toolbar action and
registered in `MainWindow._rate_tabs`). Rate edits there saved immediately
but did not refresh an open project detail view.

## Goals / Non-Goals

**Goals:** rename the two total columns ("Total in local currency" /
"Total"), hide Qty / Unit price / Total in local currency by default, refresh
the "Total" column of open project views when rates change, and present the
exchange-rate table in a modal dialog instead of a tab.

**Non-Goals:** changing column indices/order (labels and default visibility
only), changing the conversion rules, keeping the tab screen around.

## Decisions

1. **Labels only, keys unchanged.** The column keys `total` and
   `total_default` keep their indices (5 and 7), so persisted column
   configs, sorting, and cell rendering keep working; only the header msgids
   change: `total` → "Total in local currency", `total_default` → "Total"
   (existing msgid, also used by the overview). `DEFAULT_ITEM_COLUMNS`
   becomes ("code", "description", "details", "currency", "total_default").
2. **Dialog instead of tab.** The table logic moves from
   `ExchangeRatesScreen` into a new `ExchangeRatesDialog(QDialog)` in
   `dialogs.py` (next to `CurrencyDialog`): same editable Buy price / Sell
   price table with immediate `set_exchange_rate` saves and an error label
   that reverts invalid input, plus a Close button. The dialog emits
   `rates_changed` after each stored change; `MainWindow` connects it to a
   refresh of all open project detail screens, and also refreshes them
   after the dialog closes. `_rate_tabs`, `open_rates_tab`,
   `close_rates_tab`, and the tab-lifecycle wiring are removed;
   `exchange_rates.py` is deleted; the toolbar action opens the dialog via
   `exec()`.
3. **Immediate save kept.** Cell edits persist right away (undoable per
   change via `set_exchange_rate` in `MUTATING_METHODS`), exactly as the tab
   did; no OK/Cancel semantics are introduced.

## qt-ui-design considerations

Applied (desktop, pointer + keyboard): the dialog is a native modal QDialog
with a keyboard-operable table (arrows/F2/typing), an always-visible error
label instead of a modal-on-modal for invalid input, and a Close button
reachable by keyboard (default button, Esc closes). All strings go through
`tr`/`trf` and tolerate translation expansion (labels wrap). Not
applicable: motion, color tokens (no custom painting), embedded sections,
RTL flipping, AI-UX.

## Risks / Trade-offs

- Users with a saved `columns/project-itemsVisible` keep their old set (the
  new default applies to fresh configs); the Columns dialog exposes all
  columns — existing ColumnConfig semantics, unchanged.
- Removing the tab means the rate table is only reachable via the toolbar
  action on a project detail tab — accepted by the request.
