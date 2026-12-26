# Tasks

## 1. Theme module

- [x] 1.1 Create `src/pinke/theme.py` with the friendly light palette (BACKGROUND, SURFACE, PRIMARY, ACCENT, TEXT, HEADER_BG, SELECTED_COLOR) and view helpers: styled buttons/labels, `make_app_bar` (title + File/CBS/Help dropdown menus), `make_toolbar`, `make_table` (GridLayout with bold header row + add_row helper); set the window background in `PinkeApp.build`; verify with new tests in `tests/test_app.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`

## 2. Menu bar on all screens

- [x] 2.1 Add the shared app bar with dropdown menus to all four screens in `src/pinke/app.py`: File (New project, Quit), CBS (CBS templates), Help (About popup); menu actions navigate via the ScreenManager / stop the app; verify menu presence and actions with tests in `tests/test_app.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`

## 3. Toolbar on all screens

- [x] 3.1 Add a per-screen toolbar below the app bar with the primary action buttons exactly once: list screen (Add project, CBS templates), detail (Back, Add item), CBS overview (New, Rename, Open, Delete — moved from the bottom row), CBS editor (Back, Add, Save, Up, Down, In, Out, Delete — moved from the bottom action row, detail form stays below the list); wire them to the existing handlers; verify buttons appear once with the expected labels and still work via tests in `tests/test_app.py`

## 4. Tables for line items, CBS overview, and CBS editor

- [x] 4.1 Render the project detail line items as a table (columns CBS code, Description, Qty, Unit price, Total, Delete action) with header row inside the ScrollView; verify structure and content with tests in `tests/test_app.py`
- [x] 4.2 Render the CBS template overview as a table (columns Template, Kind) with selectable highlighted rows; verify with tests in `tests/test_app.py`
- [x] 4.3 Render the CBS entry editor as a table (columns Code indented by depth, Description) with selectable highlighted rows and the detail form below the list; update existing selection-editor tests to the table structure; verify via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`

## 5. Integration check and commit

- [x] 5.1 Run the full suite `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass
- [x] 5.2 Sync the delta specs into the main specs (`openspec sync specs`), archive the change (`openspec archive change modern-friendly-ui`), and commit the result in one git commit whose message references `modern-friendly-ui`

## Workflow follow-up

- Commit convention (AGENTS.md): one git commit per implemented OpenSpec change, message references the change name.
