# Design

## Context

`CbsManagerScreen` is a `SelectableTableScreen` (table Template | Kind, name
input, toolbar New/Rename/Open/Delete). `ProjectListScreen` is the model to
follow: `OverviewTree` (drag'n'drop via screen callbacks `drop_target` /
`handle_drop`), `TreeSort`, `CollapseTracker`, `ProjectEditorPanel` +
`FolderEditorPanel` in a splitter with a persisted panel width, clipboard
(copy/cut/paste/duplicate), expand/collapse/expand-to-level. Storage folders
(`FolderRow`) currently only group projects.

## Decision

**Storage**: one `folders` table with a `kind` column ("project" default,
"template" for CBS) — project and template folders are separate hierarchies
sharing the table; `_subtree_ids` and `_require_folder_parent` become
kind-scoped. `cbs_templates` gains `description`, `folder_id`, `position`.
`_migrate` already adds missing columns additively, so old databases upgrade
in place. New methods: `update_template`, `move_template`, `copy_template`
(deep-copies entries via the existing per-entry copy logic, unique template
name "<name> (copy)"/"(copy n)"). Folder methods take `kind="project"` by
default, so the project overview is unchanged. All new mutating methods go
into `MUTATING_METHODS`.

**Screen**: `CbsManagerScreen` becomes a tree screen mirroring
`ProjectListScreen`: kinds "folder" and "template", columns Template /
Description, click → panel right (reused `FolderEditorPanel` for folders —
the screen passes `kind="template"` on create — and a new
`CbsTemplateEditorPanel` with name + description for templates), double-click
on a template opens its editor tab, DnD via the same `drop_target` /
`handle_drop` pattern (move_template / move_folder), clipboard with
copy_template / copy_folder, expand/collapse tools. Toolbar on the CBS
overview tab mirrors the project overview exactly (Add template, New folder,
Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level…)
with the same shortcuts. Template/folder deletion asks for confirmation like
projects. The built-in template stays non-deletable and shows its (seeded)
description.

**Panels**: new `CbsTemplateEditorPanel(EditorPanelBase)` — name input,
`DescriptionField`, Save/Delete/Close, `show_new(folder_id)` /
`show_template()` / `field_values()`, mirroring `FolderEditorPanel`.

## Non-applicable qt-ui-design sections

The screen reuses the established overview patterns (tree + splitter panel,
persisted panel width, native icons, gettext texts, header-click sorting with
persisted widths), so layout/typography/color/motion sections are already
covered by the project overview's design; this change applies the same
patterns to the CBS overview. Keyboard navigation comes from the native tree
and the toolbar shortcuts added previously.
