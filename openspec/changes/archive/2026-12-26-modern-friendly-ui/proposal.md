# Proposal

## Why

`pinke` currently looks like a bare default Kivy app: plain gray widgets, no menu, no toolbar, and the line items, CBS template list, and CBS entry list are rendered as plain text rows. A modern, friendly appearance with a menu and a toolbar makes the app feel like a real desktop application, and tables with aligned columns make costs and structure plans far easier to scan.

## What Changes

- New `src/pinke/theme.py`: a friendly light color palette (background, surface, primary, accent, text, header) plus shared styling helpers (app bar, toolbar, table builder, selectable row cells), applied app-wide including the window background.
- **Menu bar** on every screen: an app bar with the app name and menus — File (New project, Quit), CBS (CBS templates), Help (About) — implemented as dropdown menus.
- **Toolbar** on every screen below the menu bar with that screen's primary action buttons (project list: Add project, CBS templates; project detail: Back, Add item; CBS overview: New, Rename, Open, Delete; CBS editor: Back, Add, Save, Up, Down, In, Out, Delete). The CBS action buttons move from below the list into the toolbar — still exactly once per view and still acting on the selected row.
- **Tables** (GridLayout with a header row and aligned columns) for:
  - the line items of a cost estimate (project detail): columns CBS code, Description, Qty, Unit price, Total, plus the row's Delete action;
  - the CBS overview: columns Template, Kind (built-in or user);
  - the CBS editor: columns Code (indented by hierarchy depth), Description — rows stay selectable with highlight.
- The selection-based editing from `selection-based-cbs-editor` is unchanged; only the presentation (tables, toolbar, menu, theme) changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: the application shell gains a friendly modern theme, a menu bar with dropdown menus, and a per-screen toolbar with the primary actions.
- `line-item-estimation`: line items of a project are displayed in a table with aligned columns (CBS code, description, quantity, unit price, total).
- `cbs-template-management`: the CBS overview and the entry view are rendered as tables; the action buttons (New/Rename/Open/Delete and Add/Save/Up/Down/In/Out/Delete) appear exactly once, in the toolbar, acting on the selected row.
- `cbs-hierarchy`: entry rows in the CBS editor table keep their left alignment, indentation by depth, and selection highlight.

## Impact

- `src/pinke/theme.py` (new): palette constants and view helpers (app bar with menus, toolbar, table/grid builder, styled buttons/labels).
- `src/pinke/app.py`: all four screens get the app bar (menu + toolbar); the project detail line items, the template list, and the entry list become GridLayout tables with header rows; selection/highlight logic unchanged; bottom forms stay where they are (name input + template picker on the list screen, item inputs on the detail screen, detail form below the entry list).
- `tests/test_app.py`: new tests for theme application, menu bar/menus, toolbar buttons per screen, and table structure (GridLayout with expected columns/header), plus updated tests where layouts changed.
- No changes to models, validation, storage, schema, or the seed.
- Assumptions: "menu" means dropdown menus in a top app bar (Kivy core has no native menu bar); "toolbar" means one row of primary action buttons per screen below the menu bar; tables use aligned columns with a header row; the friendly look is a light theme with a primary/accent palette — no external theming library (project depends on Kivy core only).
