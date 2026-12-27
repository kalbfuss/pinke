# Proposal

## Why

Line items are captured and edited in a modal dialog, while projects are
edited in a detail panel beside the overview tree. The two editing
experiences are inconsistent, the line-item table's columns are fixed, the
line item's own text is labeled "Description" although the CBS template
entry's description is what users look for, and that template description
is not shown in the table at all.

## What Changes

1. **Detail panel for line items.** Selecting a line-item row opens an
   editable detail panel beside the items table, oriented at the project
   detail panel: all fields (CBS code, Details, Qty, Unit price), Save and
   Delete buttons, a close symbol, create mode via the Add item toolbar
   action, and a user-adjustable, persisted panel width. The modal
   LineItemDialog is removed.
2. **Configurable columns.** The items table gets the same column
   configuration as the project overview: a gear button at the header's
   right end opens the Columns dialog (visibility + order), persisted in
   the preferences; the CBS code column stays locked first. The column
   machinery is generalized into a shared `ColumnConfig` helper used by
   both screens.
3. **Rename to "Details".** The line item's own text is relabeled from
   "Description" to "Details" (table column and panel field) and becomes
   optional — an empty Details value is accepted.
4. **CBS description column.** The table gains a "Description" column
   showing the description of the line item's CBS entry from the project's
   template (localized like the CBS screens).

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `line-item-estimation`: line items are edited in a detail panel instead
  of a modal dialog; the Details text is optional; the items table has a
  configurable column set including the CBS entry description.

## Impact

- `src/pinke/app.py`: new `ColumnConfig` helper (generalized from the
  overview screen) and `LineItemEditorPanel`; `ProjectDetailScreen` rework
  (splitter + panel, six-column table, panel-driven add/edit/delete);
  `ProjectListScreen` slimmed down to use `ColumnConfig`.
- `src/pinke/dialogs.py`: `LineItemDialog` removed.
- `src/pinke/storage.py`: line-item description optional (no longer
  required non-empty).
- `src/pinke/i18n.py` + locale: new msgid "Details"; msgids freed by the
  dialog removal ("Edit item", "Price", "line item does not exist",
  lowercase "description") removed from the catalog; "CBS code" and "Qty"
  declared as variable-looked-up header msgids.
- `tests/`: dialog tests migrated to panel tests; items-table column
  assertions updated to the six-column layout; new tests for the panel,
  the column configuration, the CBS description column, and optional
  Details.
