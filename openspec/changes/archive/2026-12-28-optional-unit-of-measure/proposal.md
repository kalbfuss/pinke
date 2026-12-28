# Proposal

## Why

Every line item is currently entered as quantity x unit price with a unit
of measure, but many costs are plain amounts ("travel flat 200.00 CHF") that
users should not have to split into quantity and price. The use of the
unit of measure should be optional per line item: when deactivated, the
unit and unit-price fields are locked and the cost table takes the costs
in local currency directly instead of a quantity.

## What Changes

- **Boolean property `use_unit` on line items** (default true): when true,
  the item is quantity x unit price with a unit of measure (current
  behavior); when false, the allocation rows carry direct costs in the
  item's local currency and the line total is their sum (no unit price,
  no unit of measure applied).
- **Checkbox in the detail panel** above the "Unit of measure" combobox
  ("Use unit of measure"): unchecking grays out and locks the "Unit of
  measure" and "Unit price" fields; checking re-enables them. New items
  default to checked.
- **Cost table switches its quantity column:** while deactivated, the
  allocation table's "Quantity" column is headed "Cost in local currency"
  and accepts the cost directly; the row's "Total in local currency" is
  that amount and "Total" converts it as before.
- **Totals are mode-aware:** `line_total` (and the stored converted
  total, the items tree, and the allocation sums) is quantity x unit price
  when `use_unit` is true, otherwise the (sum of the) direct amount(s).
  Direct amounts may have any sign (credits), like unit prices.
- **Persistence:** new NOT NULL `line_items.use_unit` column with server
  default true; existing databases are migrated additively and keep
  `use_unit = true`.

## Capabilities

### New Capabilities
(none — extends existing capabilities)

### Modified Capabilities
- `line-item-estimation`: optional `use_unit` flag, the checkbox in the
  detail panel, locked fields, the direct-cost column in the allocation
  table, mode-aware totals.
- `sqlite-persistence`: new `line_items.use_unit` column (default true)
  and its migration.

## Impact

- `src/pinke/models.py`: `LineItem.use_unit`, mode-aware `line_total()`.
- `src/pinke/storage.py`: `use_unit` column (+ server default for the
  migration), mode-aware quantity/price validation in `add_line_item` /
  `update_line_item` / `set_allocations`, mode-aware `_recompute_item_total`,
  `_to_line_item`, `_clone_project`.
- `src/pinke/panels.py`: checkbox above the unit picker, enable/disable of
  unit + price fields, mode-aware quantity-column header and totals,
  `field_values()` gains `use_unit`.
- `src/pinke/project_detail.py`: pass `use_unit` through the save path;
  items tree shows "-" for Qty/Unit price of direct-cost items and uses the
  mode-aware amounts in the group columns.
- `src/pinke/i18n.py` + `src/pinke/locale/`: new msgids ("Use unit of
  measure", "Cost in local currency"), German translations, recompiled
  catalogs.
- `tests/`, specs as listed above.
