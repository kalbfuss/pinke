# Proposal: CBS editor's Add action uses the page-with-plus icon

## Problem

In the tab that edits a CBS template, the toolbar's Add action (new entry)
uses the generic `SP_FileDialogNewFolder` standard icon, while Add project,
Add item, and Add template all use the large white page with a plus badge.
Creating something new should look the same everywhere.

## Change

The `add` ActionSpec of `CbsEntriesScreen` in `MainWindow._toolbar_actions`
uses `make_page_with_plus_icon()` — the same icon as Add project — instead of
`QStyle.SP_FileDialogNewFolder`.

## Scope

- In scope: one ActionSpec icon in `app.py`, one test, app-shell spec wording.
- Out of scope: all other toolbar icons, the Add action's behavior.
