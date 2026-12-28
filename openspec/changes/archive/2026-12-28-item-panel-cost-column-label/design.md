# Design

## Context

`LineItemEditorPanel._apply_alloc_headers` (src/pinke/panels.py) already
computes `use_unit` and `same_currency` (`_uses_project_currency`) for the
total columns' labels/visibility (change `item-panel-total-columns`). The
quantity column is headed "Quantity" in unit mode and "Cost in local
currency" in direct-cost mode. `update_totals` computes per-row and grand
totals; the totals row's quantity cell is currently always empty.

## Goals / Non-Goals

**Goals:** in direct-cost mode, head the cost column "Total" (project currency)
or "Local total" (foreign currency); display entered costs and the grand total
with the currency appended (display only); show the grand total of the
entered costs in the last cell of the cost column.

**Non-Goals:** no change in unit mode (plain numbers, empty qty totals cell);
no change to the computed total columns; no new msgids ("Total" / "Local
total" exist); no catalog changes.

## Decisions

- Labels: extend the `qty_header` conditional in `_apply_alloc_headers` —
  "Quantity" if use_unit, else "Total" if same_currency, else "Local total".
- Currency display: a `_CostColumnDelegate(QStyledItemDelegate)` on the
  quantity column overrides `displayText` only: in direct-cost mode it
  formats a parseable value with `format_amount(amount, item currency)`;
  otherwise it returns the raw value. The model keeps the raw text in both
  DisplayRole and EditRole, so `item.text()`, the save path, and the editor
  all keep the raw number — the currency is display-only (verified
  offscreen: model roles stay raw, editor gets the raw value).
- Grand total in the cost column: `update_totals` sets the totals row's
  quantity cell to `format_amount(grand_local, local_currency)` in direct-cost
  mode (empty in unit mode). The delegate passes non-numeric text through, so
  this formatted string displays as-is.
- qt-ui-design: right-aligned numeric column as before, labels via `tr()`.

## Risks / Trade-offs

- Tests asserting the direct-cost header must expect "Total"/"Local total"
  now; the currency display is asserted through the delegate's displayText.
