# Design

## Context

`pinke` is a Python/Kivy app following MVC: model in `src/pinke/models.py` + `src/pinke/cbs.py`, shared rules in `src/pinke/validation.py`, controller in `src/pinke/storage.py` (SQLAlchemy-only), views in `src/pinke/app.py`. The archived change `edit-cbs-entries` made the CBS entry view an editor with six per-row buttons (Edit, Up, Down, In, Out, Delete) and put the template rename input inside the entry view. This change reworks the UI to selection-based editing: select a row, act via a single action bar. The storage API already supports every action (`create_template`/`rename_template`/`delete_template`, `add_entry`/`update_entry`/`delete_entry`/`move_entry`/`indent_entry`/`outdent_entry`), so only the views change. See proposal.md for motivation and the delta spec for requirements.

## Goals / Non-Goals

**Goals:**
- Template overview: templates selectable by clicking a row (highlighted); the name input plus New / Rename / Open / Delete each appear exactly once below the list and act on the selected template. The rename input moves here from the entry view.
- Entry view: entries selectable by clicking a row (highlighted, still tree-indented and left-aligned); the detail form below the list shows the selected entry's code, description, and parent (blank when nothing is selected); Add / Save / Up / Down / In / Out / Delete each appear exactly once and act on the selection.
- No per-row action buttons remain.

**Non-Goals:**
- No changes to model, validation, storage, or schema — this is a pure view rework.
- No multi-select, no keyboard shortcuts, no drag-and-drop.
- Navigation buttons (Back) stay in the screen headers; "each button once" applies to the action buttons of the CBS views.
- Delete of templates/entries stays immediate (no confirmation), as before.

## Decisions

- **Selection model.** Each screen keeps `self._selected_id` (template id or entry id, None = no selection). List rows are `Button`s (the label text) whose `on_release` sets the selection and refreshes. The selected row is highlighted via `background_color` (a distinct blue vs. the default); all other rows use the default. Refresh rebuilds the list and re-applies the highlight from `_selected_id`.
- **Template overview layout** (`CbsManagerScreen`): header (Back + title) → scrollable template list (selectable rows) → error label → one form row with the name input + New and Rename buttons → one action row with Open and Delete. New creates a template from the name input; Rename applies the name input to the selected template; Open switches to the entry view of the selected template; Delete deletes the selected template (built-in protection stays in storage and surfaces as an error message).
- **Entry view layout** (`CbsEntriesScreen`): header (Back + template title) → scrollable entry list (selectable rows, tree-indented, left-aligned) → detail form below the list: code input, description input, parent spinner, and the action row with Add / Save / Up / Down / In / Out / Delete, each exactly once. Selecting a row loads its code/description/parent into the detail form; with no selection the form is blank and Add inserts a new entry. Save is a no-op (with an error message) without a selection; Up/Down/In/Out/Delete likewise act on the selection only.
- **Add vs. Save semantics.** Add always inserts a new entry from the current form values (top level or under the picked parent) and then selects the new entry. Save applies the form to the selected entry via `update_entry`. After Add/Save/Delete/move/indent/outdent the list refreshes and the selection is updated (or cleared when the selected entry was deleted).
- **The old rename row in the entry view is removed**; renaming happens only in the overview.
- **MVC mapping.** All changes are in `app.py` (views). Storage methods and validation rules are reused unchanged; `CbsEntry.position`, tree order, and indentation rendering from the previous changes are reused as-is.

## Risks / Trade-offs

- [Risk] With 917 BKP entries, a selectable-button list is still long → Mitigation: the list is already in a ScrollView; rows stay single-line; selection highlight makes the current row visible.
- [Risk] Users may expect per-row actions → Mitigation: spec'd selection model (click row, then act); the detail form below the list shows what the selection is.
- [Risk] Save/Add confusion (two submit buttons) → Mitigation: Add inserts a new entry from the form, Save edits the selected one; with no selection the form is blank and only Add makes sense; both are labeled clearly and tested.

## Migration Plan

- Pure UI change, no data migration. Existing databases, templates, entries, and orderings are untouched; the app simply presents the same data with the new selection-based editor.

## Open Questions

None blocking. Deferrable: whether Delete should get a confirmation popup later (currently immediate for CBS elements, as before), and whether the selected template should be remembered across screen switches (currently reset to none).
