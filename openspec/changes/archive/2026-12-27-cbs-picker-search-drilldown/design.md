# Design

## Context

`LineItemEditorPanel` in `panels.py` has a `code_combo` (plain `QComboBox`)
filled by `_load_codes()` with all lowest-level entries of the project's
template, indented by depth (`INDENT * depth + localized_entry_label`).
`_select_code()` selects a code, adding it as an extra item when missing
(legacy codes outside the leaf set). Validation still requires a
lowest-level code on save.

## Goals / Non-Goals

**Goals:** a search field at the top of the CBS picker filtering candidate
(lowest-level) entries by code and description (including ancestors'
descriptions); the dropdown shows only first-level entries when opened and
drills into the next level when a parent entry is clicked; the current
selection survives popup opens and retranslation.

**Non-Goals:** changing which codes are valid (only lowest-level entries
stay selectable), changing storage or the leaf-rule validation, keyboard
navigation inside the popup beyond the default combo behavior.

## Decisions

1. **New `CbsCodeCombo(QComboBox)` in `panels.py`.** Keeps the `QComboBox`
   API (`currentData`, `findData`, `activated`) so `selected_code()` and the
   legacy extra-entry logic keep working. It stores the template's entries
   (`set_entries`) and maintains a current level (`None` = roots). Internal
   state: `_children` map (parent id or None -> ordered children via
   `sort_entries_tree`), `_leaf_ids`, `_search` text, `_rows` (entry per
   model row).
2. **Popup opens at the first level.** `showPopup()` is overridden: when
   the search is empty, the level resets to the roots and the model is
   repopulated, then the base `showPopup()` runs. The current code is
   captured before repopulating and re-added as an extra item when it is
   not part of the level (same mechanism `_select_code` already uses), so
   the selection is never lost by opening the dropdown.
3. **Click drills down.** `activated` is handled: if the activated entry
   has children, the level becomes that entry, the model is repopulated
   with its children, the current index is cleared (a parent is not a
   selectable code), and `showPopup()` reopens the dropdown showing the
   next level. Activating a leaf behaves like a normal combo (select +
   close).
4. **Search filter.** `set_search_text()` (wired to the search field's
   `textChanged`): with non-empty text the model lists the lowest-level
   entries whose code or localized title contains the text
   (case-insensitive), or whose ancestor's code/title contains it —
   so searching a parent description shows its leaves. Empty text
   restores the level view.
5. **Panel layout.** The form's CBS code row gets a small vertical container:
   search `QLineEdit` on top, combo below — the search field sits at the
   top edge of the picker. Placeholder `tr("Search CBS codes")` (new
   msgid, catalogs refreshed).
6. **Panel glue.** `_load_codes()` now only calls
   `code_combo.set_entries(template, entries)`; `show_new()` selects the
   first leaf via `_select_code()` (create mode keeps a valid default);
   `show_item()`/`retranslate()` keep using `_select_code(code)`, which
   adds a missing code as an extra entry and selects it.

## Risks / Mitigations

- `QComboBox.clear()` resets the current index; mitigated by capturing and
  restoring the current code inside `_populate()`.
- Popup behavior under the offscreen test platform: tests drive
  `showPopup()`/`activated` directly; no real mouse events needed.
