# Design

## Context

`pinke` is a Python/Kivy app (Kivy core only, no KivyMD) following MVC: model `models.py`/`cbs.py`, rules `validation.py`, controller `storage.py` (SQLAlchemy), views `app.py`. The CBS views are selection-based since `selection-based-cbs-editor`: rows selectable with highlight, single action buttons, detail form below the entry list. Currently all screens are plain stacked layouts with default gray widgets, a header row with Back + title, and no menu or toolbar. See proposal.md for motivation and the delta specs for requirements.

## Goals / Non-Goals

**Goals:**
- A modern, friendly light theme applied app-wide from one place (`src/pinke/theme.py`): palette, window background, app bar, toolbar, tables, styled buttons/labels.
- A menu bar (app bar) at the top of every screen with dropdown menus: File (New project, Quit), CBS (CBS templates), Help (About).
- A toolbar below the app bar on every screen with that screen's primary action buttons exactly once; the CBS action buttons move into the toolbar (selection behavior unchanged).
- Tables (GridLayout with header row, aligned columns) for the project detail line items, the CBS template overview, and the CBS entry editor.

**Non-Goals:**
- No new dependencies (Kivy core only): menus are DropDown widgets, tables are GridLayouts, theming is palette + widget properties (no custom shaders/rounded corners beyond background colors).
- No change to behavior, data, validation, storage, or the selection model — presentation only.
- Project list rows keep their current per-row Open/Delete buttons (the user asked for tables in the cost-estimate line items, the CBS overview, and the CBS editor — not the project list); the project list still gets the app bar + toolbar.
- Dark mode, animations, icons (no icon assets available) — text buttons with the palette.

## Decisions

- **Theme module.** New `src/pinke/theme.py` (view layer) holds the palette — `BACKGROUND`, `SURFACE`, `PRIMARY`, `ACCENT`, `TEXT`, `HEADER_BG`, plus existing `SELECTED_COLOR` moved there — and helpers: `style_button`/`left_aligned_button` (already exists in app.py; move to theme.py), `make_app_bar(menus)`, `make_toolbar(buttons)`, `make_table(headers, col_weights)` returning a GridLayout with a bold header row, `header_label`, `cell_button`. All screens import from theme.py, so the look stays consistent and changeable in one place. Window background set from `BACKGROUND` in `PinkeApp.build`.
- **Menu bar.** A top app bar (BoxLayout, header background, app title "pinke" + menu buttons File/CBS/Help). Each menu button opens a `kivy.uix.dropdown.DropDown` with buttons; actions dispatch through the ScreenManager (File→New project: switch to list screen and focus the name input; Quit: `App.get_running_app().stop()`; CBS→CBS templates: switch to "cbs"; Help→About: Popup with version/info). The app bar is built by a shared helper and added to every screen, so menus are identical everywhere.
- **Toolbar.** A BoxLayout directly under the app bar per screen with that screen's primary buttons (text + primary color). List screen: "Add project" (uses the name input + template spinner at the bottom), "CBS templates". Detail: "Back", "Add item". CBS overview: "New", "Rename", "Open", "Delete" (these move from the bottom row into the toolbar; the name input stays at the bottom of the overview). CBS editor: "Back", "Add", "Save", "Up", "Down", "In", "Out", "Delete" (moved from the bottom action row into the toolbar; the detail form stays below the list). This keeps "each action button exactly once, acting on the selection" — only the location changes to the toolbar.
- **Tables.** `make_table(headers, weights)` returns a `GridLayout(cols=len(headers))` with `col_default_width` unset and per-column `size_hint_x` weights; first row = bold header labels; data rows added cell by cell (size_hint_y=None, height=40). All inside the existing ScrollView. Line-item table columns: CBS code (0.12), Description (flex), Qty (0.08), Unit price (0.1), Total (0.1), Delete action (0.08). Template table: Template (flex), Kind (0.15). Entry table: Code (0.15, indented by depth via padding), Description (flex). In the two selectable tables each cell is a left-aligned Button; clicking any cell selects the row, and all cells of the selected row get `SELECTED_COLOR` (highlight). The detail line-item cells are plain Labels plus a Delete Button cell.
- **MVC mapping.** `theme.py` and `app.py` are view-only; models/validation/storage untouched. Tests assert structure headlessly: app bar with the three menus present on each screen, toolbar buttons exactly once with expected labels, tables are GridLayouts with the expected number of columns and a header row, window background equals the palette background, selected row cells highlighted.

## Risks / Trade-offs

- [Risk] GridLayout cells must be added in exact column order and rows must be complete → Mitigation: a `add_row(cells)` helper on the table builder keeps ordering explicit; tested by column count and header text.
- [Risk] Making every cell a Button changes hit areas → Mitigation: selection handler is bound per cell with the row's entry/template; tests click a cell and assert selection + form fill.
- [Risk] Toolbar + app bar + scroll + forms exceed small window heights → Mitigation: app bar and toolbar are fixed 40px rows; only the table scrolls; forms stay fixed at the bottom.
- [Risk] Moving CBS buttons into the toolbar contradicts the previous spec wording "below the list" → Mitigation: the delta specs explicitly MODIFIED that requirement to "in the toolbar" (still once, still selection-based).

## Migration Plan

- Pure presentation change: no data, schema, or behavior migration. Existing databases and content render in the new theme/tables automatically on next launch.

## Open Questions

None blocking. Deferrable: icon glyphs for toolbar buttons once an icon font is available; dark mode; making the project list itself a table with selection-based actions (currently unchanged per scope).
