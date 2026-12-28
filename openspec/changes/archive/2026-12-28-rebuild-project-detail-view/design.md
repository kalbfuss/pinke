# Design

## Context

`ProjectEditorPanel` (`panels.py`) is the project detail view shown right of
the overview tree; it grew through incremental changes (`subprojects-section-no-gap`,
`project-phases`, `project-panel-push-down-scroll`,
`project-panel-drag-grip-label-gap`). The user wants it deleted and rebuilt
from scratch with an explicit structure. The external contract is fixed by
the callers: `overview.py` wires the buttons/trees and reads
`field_values()`, `selected_folder_id()`, `pending_*_order()`, etc.; the
tests drive the same attributes plus `content_layout`, `scroll_area`,
`content`, `description` (with `handle`, `edit`, `label`, `splitter=None`).

## Goals / Non-Goals

**Goals:** a clean, from-scratch `ProjectEditorPanel` implementing exactly the
requested structure: X close button top-right; form rows Name, Folder,
CBS template, Currency, Sponsor, Project manager, Location; the
push-mode short-description editor (mouse-adjustable height, persisted,
visible grip) flush under the form, then the Subprojects section (label,
normal gap, Pos./Name tree, Add/Edit/Delete row), a normal gap, the Project
phases section (identical), then error label and Save/Delete last; all
content inside a vertical scroll area (horizontal off); Pos. column
fitted to its two-digit content, Name column stretching; width adjustment
and persistence stay in the overview's `PanelWidthController`.
**Non-Goals:** no behavior change — dialogs, delete confirmations, and
save-on-Save-only semantics stay in `overview.py`/`dialogs.py`/`storage.py`;
the folder panel and line-item panel are untouched; the external attribute
contract is preserved so existing tests pass unchanged.

## Decisions

1. Replace the whole `ProjectEditorPanel` class body with a fresh
   implementation organized into small builder methods:
   `_build_form()` (the seven labeled rows in the requested order),
   `_make_list_tree()` (shared two-column `ReorderableTree`: Pos.
   `ResizeToContents`, Name `Stretch`, 60–90 px capped),
   `_make_button_row()` (Add/Edit/Delete + stretch),
   `_assemble_layout()` (content widget in a `QScrollArea` with the
   spacer pattern: flush description→subprojects label, gap label→tree,
   gap between the sections, trailing stretch).
2. Keep every public attribute/method name the callers and tests use
   (`name_input`, `folder_combo`, `template_combo`, `currency_combo`,
   `sponsor_input`, `manager_input`, `location_input`, `description`,
   `description_label`, `description_edit`, `subprojects_label/tree`,
   `add/edit/delete_subproject_button`, `phases_*`, `scroll_area`,
   `content`, `content_layout`, `show_new`, `show_project`, `field_values`,
   `selected_*`, `refresh_*`, `pending_*`/`clear_pending_*`,
   `selected_subproject_id`/`selected_phase_id`, `_set_*_visible`,
   `_on_*_reordered`, `retranslate`, plus the `EditorPanelBase` members).
3. Tests: existing panel tests unchanged (contract identical); add one
   structure test walking `content_layout` and asserting the element
   order and the section/table/button shapes.

## qt-ui-design notes

Desktop app; rebuild of an existing screen with native PySide6 widgets only
(QLineEdit, QComboBox, QPlainTextEdit-based editor, QTreeWidget-based
trees, QPushButton, QToolButton, QScrollArea). Tab order follows the visual
order (close button created first; scroll area and drag grip take no
focus); the close button keeps its 24x24 minimum target; the drag grip is an
8 px inline strip with grip line and SizeVer cursor like the other splitter
handles; labels word-wrap for translation expansion; no new colors (palette
tokens), no new user-visible strings beyond the existing tr() texts, so no
gettext changes.
