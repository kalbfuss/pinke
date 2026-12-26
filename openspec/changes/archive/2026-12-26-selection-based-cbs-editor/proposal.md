# Proposal

## Why

The CBS editor built in `edit-cbs-entries` puts six action buttons (Edit, Up, Down, In, Out, Delete) on every entry row. With hundreds of BKP entries this clutters each row and does not scale. The rename field for the CBS template also sits inside the entry view, although renaming belongs to the template overview. The editor should instead work selection-based: select a row, then act on the selection via a single set of buttons; the details of the selected entry are shown below the list; the template rename input lives in the template overview, where templates are selectable and edited via single buttons.

## What Changes

- `cbs-template-management` (UI only; model, validation, and storage are unchanged):
  - Template overview (`CbsManagerScreen`): templates are selectable by clicking their row (selected row highlighted). The name input and the action buttons — New, Rename, Open, Delete — each appear exactly once below the list and apply to the selected template. The rename input moves here from the entry view.
  - Entry view (`CbsEntriesScreen`): entries are selectable by clicking their row (highlighted, still tree-indented and left-aligned). Below the list, a detail form shows the selected entry's code, description, and parent (blank for a new entry). The action buttons — Add, Save, Up, Down, In, Out, Delete — each appear exactly once and apply to the selection (Add inserts from the form at top level or under the chosen parent).
- No per-row buttons remain; no schema, validation, or storage changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cbs-template-management`: the CBS management views become selection-based — in the template overview the templates are selectable and New/Rename/Open/Delete appear once (rename input in the overview); in the entry view entries are selectable, the selected entry's details are shown in a form below the list, and Add/Save/Up/Down/In/Out/Delete appear once and act on the selection.

## Impact

- `src/pinke/app.py` only: rework `CbsManagerScreen` (selectable template rows, name input + single New/Rename/Open/Delete buttons) and `CbsEntriesScreen` (selectable entry rows, detail form below the list, single Add/Save/Up/Down/In/Out/Delete buttons); remove the per-row buttons and the rename row from the entry view.
- `tests/test_app.py`: update the CBS UI tests to the selection-based flow and add coverage for selection, single buttons, details-below-list, and rename-in-overview.
- `src/pinke/cbs.py`, `src/pinke/validation.py`, `src/pinke/storage.py`: unchanged — the existing storage API (`create_template`/`rename_template`/`delete_template`, `add_entry`/`update_entry`/`delete_entry`/`move_entry`/`indent_entry`/`outdent_entry`) already supports every action.
- Assumptions: "each button only once" applies to the action buttons of each CBS view (navigation buttons like Back stay in the header); clicking a row selects it, clicking again keeps the selection; Add uses the form with a blank selection, Save applies the form to the selected entry; Delete asks for confirmation only where it already did (project deletion), CBS entry/template deletion stays immediate as before.
