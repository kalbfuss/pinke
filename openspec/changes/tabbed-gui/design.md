# Design: tabbed-gui

## Context

`src/pinke/app.py` today holds a `MainWindow` with a `QStackedWidget` of four
singleton screens (`ProjectListScreen`, `ProjectDetailScreen`,
`CbsManagerScreen`, `CbsEntriesScreen`) and rebuilds a text-button toolbar on
every `show_screen()` call. The project overview is a scroll area with per-row
Open/Delete buttons, and the project detail has an input row below the line-item
table. Storage, models, and validation are unchanged by this change; all work is
in the view layer. See proposal.md for motivation and the delta specs for the
required behavior.

## Goals / Non-Goals

**Goals:**
- Replace stacked-screen navigation with a tabbed workspace (QTabWidget) while
  keeping the existing screen classes as the tab contents.
- Icon toolbar driven by the active tab.
- Modal dialogs for creating projects and line items.
- Project overview as a full-width table with double-click to open.

**Non-Goals:**
- No changes to `models.py`, `cbs.py`, `storage.py`, `validation.py`, or the
  database schema.
- No UI for editing existing line items (none exists today; see Open Questions).
- No changes to the CBS input rows (template name input, entry detail form).

## Decisions

### 1. QTabWidget as central widget, tabs owned by MainWindow
`MainWindow` replaces the `QStackedWidget` with a `QTabWidget`
(`setTabsClosable(true)`, `setMovable(true)`). The overview tab's close button
is removed via `tabBar().setTabButton(index, QTabBar.RightSide, None)` so it
stays permanent. `MainWindow` keeps registries `{_project_tabs: dict[int,
QWidget], _template_tabs: dict[int, QWidget]}` mapping model ids to tab widgets;
`open_project()` / `open_template()` focus the existing tab on a hit and
otherwise create a new screen instance, `addTab()` it, and store it. Alternative
considered: one reusable detail screen re-bound per tab — rejected because two
open projects must show different data simultaneously.

### 2. Screen instances per tab instead of singletons
`ProjectDetailScreen` and `CbsEntriesScreen` become per-tab instances created on
open (each holds its own `project` / `template` state today anyway).
`ProjectListScreen` (overview) and `CbsManagerScreen` remain singletons. The
`show_screen(name, **context)` dispatcher is replaced by explicit methods:
`show_overview()`, `open_project(project)`, `open_cbs_overview()`,
`open_template(template)`. The Back actions and `go_back()` methods are removed;
tab switching replaces them.

### 3. Toolbar rebuilt on tab change, icons from QStyle standard pixmaps
The single `QToolBar` is rebuilt in a `currentChanged` handler from a per-view
action table (same action sets as the specs define, minus Back, plus Delete on
the overview). Each `QAction` gets an icon via `QStyle.standardIcon()` and
carries its label as tooltip/text. Standard pixmaps are used instead of
`QIcon.fromTheme()` because theme icons are not guaranteed on all three
supported platforms; the tooltip preserves discoverability. Example mapping:
Add/New → `SP_FileDialogNewFolder`, Delete → `SP_TrashIcon`, Open →
`SP_DialogOpenButton`, Save → `SP_DialogSaveButton`, Up/Down →
`SP_ArrowUp`/`SP_ArrowDown`, In/Out → `SP_ArrowForward`/`SP_ArrowBack`.

### 4. Two new dialog classes in a new module `src/pinke/dialogs.py`
`ProjectDialog` (name `QLineEdit`, template `QComboBox` defaulting to the
built-in SIA BKP template, error label, `QDialogButtonBox` Ok/Cancel) and
`LineItemDialog` (description, CBS-code combo with indented entry labels,
quantity, unit price, error label, button box). Both validate through the
existing shared rules (`validation.parse_number`, `Storage` methods) and keep
the dialog open with the error message on `ValidationError`. They are plain
QDialog subclasses whose accept logic is a callable method, so tests can drive
them without executing a modal event loop. Rationale for a separate module:
app.py is already ~800 lines; two dialog classes plus tab lifecycle would push
it past 1000 lines, against the project's "small cohesive units" rule.

### 5. Project overview as a table with row-id mapping
`ProjectListScreen` is reworked to a `QTableWidget` with the columns "Project"
and "CBS template", whole-row selection, and a `_project_ids` list mapping rows
to model ids (same pattern as the other tables). The per-row Open/Delete
buttons and the inline name/template form are removed; Delete moves to the
toolbar and acts on the selected row; Add project opens `ProjectDialog`.
Double-click (`cellDoubleClicked`) opens the project tab. Alternative
considered: single "Project" column — rejected because the template column helps
users pick a project and fills the width better.

### 6. Full-width tables via header stretch
`make_table()` sets `horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)`
so all columns share the available width; this applies to every table at once.

### 7. Tab lifecycle edge cases handled in MainWindow
- Deleting a project or template that has an open tab closes that tab.
- Detail screens emit a `title_changed(str)` signal when their title changes
  (e.g. template renamed); MainWindow updates the tab text.
- Closing a tab removes it from the registries and deletes the widget.

## Risks / Trade-offs

- [Limited standard-icon selection makes some actions (e.g. Rename) less
  obvious] → tooltips on every action; exact mapping finalized during
  implementation.
- [Modal dialogs are harder to drive in offscreen tests] → dialogs expose their
  accept logic as a plain method; tests call it directly instead of `exec()`.
- [Stale tabs after external data changes (deleted project/template)] →
  MainWindow closes affected tabs on delete (Decision 7).
- [Per-tab screen instances duplicate refresh logic] → screens already encapsulate
  their own refresh; no new duplication beyond instance count.

## Migration Plan

No data migration: the database schema and stored data are untouched. Deploy by
replacing the app; roll back with `git revert` of the change commit. Existing
tests in `tests/test_app.py` are updated to the new navigation; storage, model,
and validation tests are unaffected.

## Open Questions

- Line-item editing is required by the main `line-item-estimation` spec but has
  no UI today. This change deliberately does not add one; a future change can
  reuse `LineItemDialog` prefilled for editing (e.g. on double-click of a
  line-item row). Deferred — does not affect this change's specs or tasks.
