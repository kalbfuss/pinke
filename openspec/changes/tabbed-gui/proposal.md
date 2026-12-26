# Proposal: tabbed-gui

## Why

The current main window swaps a single stacked screen and rebuilds a text-button
toolbar per screen, so only one view is visible at a time and switching between
projects means navigating back and forth. Users want a document-style workspace:
icon toolbar, views as tabs, several projects open side by side, and direct
table interaction (double-click to open, dialogs for creation).

## What Changes

- The toolbar shows icon-based actions (with tooltips) instead of text buttons.
- All views are presented as tabs (QTabWidget) below the toolbar instead of a
  QStackedWidget. The project overview tab is permanent: it cannot be closed
  and is always present. All other tabs are closable.
- Multiple projects can be open at the same time, each in its own tab.
  Double-clicking a project row in the overview table opens that project's tab
  (or focuses it if already open). The same applies to CBS templates:
  double-clicking a template row opens its entry-editor tab.
- The project overview becomes a table (QTableWidget) instead of a scroll area
  with per-row Open/Delete buttons. Project deletion moves to a toolbar action
  that applies to the selected row (assumption, consistent with the other
  table views).
- "Add project" opens a modal dialog (project name + CBS template picker)
  instead of the inline form below the list.
- **BREAKING (UI)**: the line-item input row below the project detail table is
  removed. New line items are captured in an "Add item" dialog instead.
  Editing an existing line item remains possible as specified today.
- All tables stretch their columns to use the full available width.

## Capabilities

### New Capabilities

None. The tabbed workspace is a shell/navigation concern owned by the existing
`app-shell` capability.

### Modified Capabilities

- `app-shell`: navigation becomes tab-based (permanent overview tab, closable
  detail tabs, one tab per open project/template); the toolbar becomes
  icon-based; menu actions open the corresponding tab or dialog.
- `project-management`: the project list becomes a table with double-click to
  open; project creation happens in a dialog; deletion applies to the selected
  table row.
- `line-item-estimation`: adding a line item moves from the input row below the
  table into an "Add item" dialog; the line-item table uses the full width.
- `cbs-template-management`: double-clicking a template row opens the template
  in a tab; the CBS views become tabs of the tabbed workspace.

## Impact

- `src/pinke/app.py`: major rework of `MainWindow` (QTabWidget instead of
  QStackedWidget, icon toolbar, tab lifecycle) and of the four screens
  (project overview as table, creation dialogs, removed input row).
- `tests/`: UI tests mirroring the changed screens and navigation.
- No changes to `models.py`, `cbs.py`, `storage.py`, `validation.py`, or the
  database schema.
