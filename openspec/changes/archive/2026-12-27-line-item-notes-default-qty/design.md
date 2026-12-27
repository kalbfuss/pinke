# Design

## Context

`LineItemEditorPanel` (panels.py) has QLineEdit totals (`total_local_input` /
`total_default_input`, read-only but looking editable), an empty Qty on
`show_new()`, and no notes. `LineItem` has no notes property. The project and
folder panels already have a resizable `DescriptionField` (ui_helpers) whose
height persists in QSettings (`projectPanel/descriptionHeight` /
`folderPanel/descriptionHeight`). Storage migrates additive columns via
Alembic ops in `_migrate()`.

## Goals / Non-Goals

**Goals:** Qty defaults to "1" in create mode; the two total fields are
plain labels; a "Notes" multiline field sits at the end of the line-item
panel, height draggable by mouse and persisted (`itemPanel/notesHeight`,
default 160); `notes` is stored on the line item (additive column, empty
default, old databases migrated).

**Non-Goals:** no change to the items tree columns, totals computation,
validation, or undo (add/update/delete already versioned); the notes field
does not appear in the tree.

## Decisions

1. **Model/storage:** `LineItem.notes: str = ""`; `LineItemRow.notes =
   Column(String, nullable=False, server_default="", default="")` (same
   pattern as `cbs_code`, auto-migrated). `add_line_item`/`update_line_item`
   gain `notes: str = ""` (stripped); `_to_line_item` maps it.
2. **Panel:** constructor becomes `LineItemEditorPanel(storage, settings,
   parent=None)`; `ProjectDetailScreen` passes `window.settings`. Notes field:
   `self.notes = DescriptionField(settings, ITEM_NOTES_HEIGHT_SETTING_KEY,
   DEFAULT_ITEM_NOTES_HEIGHT, self)` added to the layout below the form with
   stretch 1; aliases `notes_label`/`notes_edit` like the other panels.
   `retranslate()` sets `tr("Notes")`; `show_new()` clears it and sets Qty to
   "1"; `show_item()` fills `toPlainText(item.notes)`; `field_values()`
   returns `"notes"`.
3. **Totals as labels:** `total_local_input`/`total_default_input` (QLineEdit,
   read-only) become `total_local_value`/`total_default_value` (QLabel, word
   wrap); `update_totals()` uses `setText`. The form-row labels keep their
   names.
4. **Save path:** `_save_item_panel` passes `notes=str(values["notes"])` to
   add/update_line_item.
5. **i18n:** new msgid "Notes" → "Notizen" via the standard pybabel flow.
6. **Tests:** totals tests use the new label attributes and assert they are
   QLabels; new tests: Qty default "1"; notes roundtrip through panel save;
   notes height persisted after a splitter drag (mirroring the project
   description tests); storage migration covered by the additive-column
   mechanism (existing persistence tests).

## Risks / Mitigations

- `add_line_item`/`update_line_item` signature change: all call sites pass
  notes as keyword or default ""; existing positional calls unaffected.
- Versioned rows: the new column follows the same additive migration as
  `currency_code`/`total_default` did.
