# Tasks

## 1. Order state and handler (src/pinke/app.py)

- [x] 1.1 `OVERVIEW_ORDER_SETTING_KEY`, `NAME_COLUMN_INDEX`,
  `OVERVIEW_COLUMN_INDEX` constants; movable header sections.
- [x] 1.2 `_column_order_keys()` (sanitize, Name first), `_apply_column_order()`,
  `_save_column_order()`, `_on_section_moved()` (Name-first invariant,
  persist, refresh layout); construction order per design.

## 2. Identity-based widths (src/pinke/app.py, ColumnWidths)

- [x] 2.1 Optional `column_keys`: keyed parse/save/apply/capture
  ("key:width" pairs), legacy positional format retained otherwise.
- [x] 2.2 `_visible_columns()` in visual order; public `refresh_layout()`.

## 3. Tests (tests/test_app.py)

- [x] 3.1 Reordering moves column with data; Name-first invariant both
  directions; order persists across restart.
- [x] 3.2 Width follows the column identity across reorder + restart;
  keyed settings format; sorting works on a moved column.

## 4. Verification and finalize

- [x] 4.1 Targeted tests pass, then the full suite once; visual check of a
  reordered overview.
- [x] 4.2 Mark tasks done, `openspec validate --strict`, archive, one git
  commit referencing the change name.
