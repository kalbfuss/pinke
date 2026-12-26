# Tasks

## 1. Template overview: selection-based editing

- [x] 1.1 Rework `CbsManagerScreen` in `src/pinke/app.py`: template rows become selectable buttons (selected row highlighted), the name input plus the buttons New / Rename / Open / Delete appear exactly once below the list and act on the selected template (rename input lives here now); verify with updated tests in `tests/test_app.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`

## 2. Entry view: selection-based editor with details below the list

- [x] 2.1 Rework `CbsEntriesScreen` in `src/pinke/app.py`: entry rows become selectable (highlighted, still tree-indented and left-aligned), the detail form (code, description, parent picker) is shown below the list and populated with the selected entry's values, and the buttons Add / Save / Up / Down / In / Out / Delete appear exactly once and act on the selection; remove the per-row buttons and the rename row; verify with updated tests in `tests/test_app.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`

## 3. Tests

- [x] 3.1 Update the existing CBS UI tests in `tests/test_app.py` to the selection-based flow and add coverage for: row selection + highlight, each action button appearing once, details of the selected entry below the list, Add/Save semantics, Up/Down/In/Out on the selection, rename in the overview, Delete of selected template/entry (incl. built-in protection); verify via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`

## 4. Integration check

- [x] 4.1 Run the full suite `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass

## Workflow follow-up

- After implementation and review, sync the delta specs into the main specs (`openspec sync specs`) and archive the change (`openspec archive change selection-based-cbs-editor`).
