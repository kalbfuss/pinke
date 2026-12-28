# Tasks

## 1. Implementation (panels.py)

- [x] 1.1 `_apply_alloc_headers`: cost column header "Total" when direct + project currency, "Local total" when direct + foreign currency
- [x] 1.2 Add `_CostColumnDelegate` (displayText appends the item currency in direct-cost mode) and register it on QUANTITY_COL; add a panel helper for the current item currency
- [x] 1.3 `update_totals`: in direct-cost mode, show the grand total of the entered costs (with currency) in the totals row's cost cell

## 2. Tests

- [x] 2.1 Update the column-matrix test (direct+foreign header "Local total", direct+same header "Total") and `test_detail_save_without_unit_stores_direct_cost` ("Total" header)
- [x] 2.2 Add assertions: grand total in the cost column's last cell (both currency cases), currency appended in displayText, editor/raw value unchanged
- [x] 2.3 Targeted modules, then the full suite

## 3. Workflow

- [x] 3.1 `openspec validate`, agent-driven merge into the main spec, `openspec validate --specs`, archive, single commit referencing `item-panel-cost-column-label`
