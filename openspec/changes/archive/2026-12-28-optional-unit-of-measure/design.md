# Design

## Context

Line items are quantity x unit price with an optional unit code (change
`2026-12-28-unit-of-measure`), edited in `LineItemEditorPanel`; the owning
`ProjectDetailScreen` saves through `Storage.add_line_item` /
`update_line_item` / `set_allocations`. The allocation table's rows carry
quantities and the item's quantity is their sum; `line_total` is
quantity x unit_price. See proposal.md for motivation.

## Goals / Non-Goals

**Goals:**
- Per-line-item boolean `use_unit` (default true) with a checkbox in the
  detail panel above the unit combobox.
- When false: unit combobox and unit-price field disabled; the allocation
  table's quantity column becomes a direct cost-in-local-currency input;
  totals are the sum of the direct costs (any sign allowed).
- Existing databases migrate additively; existing items keep use_unit=true.

**Non-Goals:**
- No change to the overview columns or the project total aggregation
  (they work over the stored converted totals).
- No per-allocation currency; direct costs use the item's currency.

## Decisions

- **Model:** `LineItem.use_unit: bool = True`. `line_total(item)` returns
  `quantity * unit_price` when `use_unit` is true, else `quantity` (the
  allocation rows then hold direct amounts, and the item's quantity is
  their sum, so the invariant "quantity = sum of allocation quantities"
  still holds — the column's meaning switches with the flag).
- **Schema:** `LineItemRow.use_unit = Column(Boolean, nullable=False,
  server_default=true(), default=True)`. The server default lets the
  additive `_migrate()` add the NOT NULL column to non-empty `line_items`
  tables (SQLite requires a default there); existing rows get true.
- **Storage semantics:** `add_line_item(..., use_unit=True)` and
  `update_line_item(..., use_unit=None)` (None keeps the stored flag, like
  `currency_code`). When `use_unit` is true the quantity must be positive
  and the price may have any sign (as today); when false, both the item
  quantity and the allocation-row amounts may have any sign (direct costs,
  credits allowed) — `require_price` instead of
  `require_positive_quantity` in `add_line_item`/`update_line_item`/
  `set_allocations`. `_recompute_item_total` computes
  `quantity * unit_price if use_unit else quantity`. The unit price is
  still stored when the flag is off (the locked field keeps its value), it
  is just not used in the total; the unit code is stored/validated as sent.
- **Panel:** `use_unit_checkbox` (`QCheckBox`, label tr("Use unit of
  measure")) is added as a form row directly above the unit row (creation
  order = tab order). `toggled` enables/disables `unit_combo` and
  `price_input`, re-labels the allocation table's quantity column
  ("Quantity" vs "Cost in local currency"), and recomputes totals.
  `update_totals` computes per-row `amount = quantity * price if use_unit
  else quantity`. `show_new` checks the box (new items default to unit
  mode); `show_item` sets it from the item. `field_values()` gains
  `use_unit`.
- **Screen (`_save_item_panel`):** passes `use_unit` through; parses the
  price when the flag is on (errors shown as today) and when the locked
  field still holds a valid number; an empty price with the flag off is
  stored as 0.0. The items tree renders "-" in the Qty and Unit price cells
  of direct-cost items; `_alloc_sums` uses the mode-aware per-allocation
  amount.
- **i18n:** new msgids "Use unit of measure" and "Cost in local currency";
  German msgstrs filled in, catalogs recompiled.

## Risks / Trade-offs

- Reusing the allocation `quantity` column for direct amounts keeps the
  schema unchanged; the flag disambiguates the meaning. The items tree
  shows "-" for Qty/Unit price in that mode so no misleading numbers
  appear.
- A locked price field may hold a stale value; it is preserved (not used in
  totals) so re-enabling the flag restores it.
