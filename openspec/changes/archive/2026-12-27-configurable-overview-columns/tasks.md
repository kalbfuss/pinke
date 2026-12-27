# Tasks

## 1. Column registry and cells (src/pinke/app.py)

- [x] 1.1 `OVERVIEW_COLUMNS` registry, `DEFAULT_OVERVIEW_COLUMNS`,
  `OVERVIEW_VISIBLE_SETTING_KEY`; tree constructed with all six headers and
  the Total index as numeric column.
- [x] 1.2 `_project_cells` returns one cell per column; folder rows carry
  empty cells; visibility applied to the header before `ColumnWidths` is
  constructed.

## 2. ColumnWidths with hidden sections (src/pinke/app.py)

- [x] 2.1 `_visible_columns()`, hidden-aware `_save`/`_saved_widths`/
  `_relayout`/capture/`_on_section_resized`, optional `right_strip`.
- [x] 2.2 Public `begin_update()`/`end_update()`.

## 3. Gear button and dialog (src/pinke/app.py, src/pinke/dialogs.py)

- [x] 3.1 Gear button at the header's right end, repositioned on resize,
  tooltip via `tr()`.
- [x] 3.2 `ColumnsDialog` with per-column checkboxes (Name locked);
  `_open_columns_dialog` persists the keys and applies visibility; hiding
  the sorted column clears the sort.

## 4. i18n

- [x] 4.1 pybabel extract/update, German msgstrs for "Columns" and
  "Configure columns", compile both domains.

## 5. Tests (tests/test_app.py)

- [x] 5.1 Update header/row/sort/column-width assertions to the six-column
  tree with the hidden-by-default CBS column and the button strip.
- [x] 5.2 New tests: default visibility, dialog apply + persistence across
  restart, Name locked/force-visible, sort reset when hiding the sorted
  column, button placement.

## 6. Verification and finalize

- [x] 6.1 Targeted tests pass, then the full suite once; visual check.
- [x] 6.2 Mark tasks done, `openspec validate --strict`, archive, one git
  commit referencing the change name.
