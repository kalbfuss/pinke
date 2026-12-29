# Design

## Context

Built-in BKP entries store the official German titles; the UI localizes them
via `bkp_tr` (domain `pinke-bkp`, msgids are the German titles). The CBS
entry tree already renders `localized_entry_title(template, entry)` in its
Description column, but `CbsEntryEditorPanel.show_entry` filled the
description field with the raw `entry.description`.

## Decision

- `show_entry` displays `localized_entry_title(template, entry)` — identical
  to the tree cell.
- Saving must not let the displayed translation overwrite the stored seed
  wording (otherwise the German msgid would be lost and the entry would stop
  translating). The panel remembers the bound template and offers
  `edited_description()`: in edit mode on a built-in template, when the field
  text equals the localized title of the stored description, it returns
  the stored description; otherwise the entered text. Create mode and user
  templates store the entered text unchanged.
- The delete-confirmation dialog switches from `entry_label` (raw) to
  `localized_entry_label` (localized), consistent with tree and panel.

## Non-applicable qt-ui-design sections

Text-only fix in an existing panel/dialog; no layout, color, typography, or
motion changes. Localisation rules (gettext domains, msgid = German seed
title) are already established in the project; this change follows them.
