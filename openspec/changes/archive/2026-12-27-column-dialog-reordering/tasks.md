# Tasks

## 1. Dialog rework (src/pinke/dialogs.py)

- [x] 1.1 `ColumnsDialog` as a checkable `QListWidget` filled in the passed
  order; `visible_keys()` and new `ordered_keys()`; Name row kept checked.
- [x] 1.2 Up/Down buttons with Name-first move restrictions and enabled
  state tracking.

## 2. Screen wiring (src/pinke/app.py)

- [x] 2.1 `_open_columns_dialog` passes the order, saves order + visibility,
  and applies both via new `_apply_column_configuration()` with the
  `_applying_columns` guard in `_on_section_moved`.

## 3. Tests (tests/test_app.py)

- [x] 3.1 Update existing dialog tests to the list widget.
- [x] 3.2 New tests: dialog reorder applies + persists; Name row cannot be
  moved and no row can overtake it; unchecking still works.

## 4. Verification and finalize

- [x] 4.1 Targeted tests pass, then the full suite once; visual check of
  the dialog.
- [x] 4.2 Mark tasks done, `openspec validate --strict`, archive, one git
  commit referencing the change name.
