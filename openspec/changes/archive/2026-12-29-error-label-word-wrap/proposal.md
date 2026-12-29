# Proposal: Word-wrap error labels instead of clipping long messages

## Problem

Validation error labels (`make_error_label`) do not wrap: a long message —
e.g. the German "CBS-Vorlage kann nicht geändert werden, solange das Projekt
Kosteneinträge enthält" — is clipped at the panel edge and the user cannot
read the reason.

## Change

`make_error_label` sets `wordWrap(True)` on the label, so every error label
in panels, screens, and dialogs wraps long messages onto multiple lines
instead of clipping them.

## Scope

- In scope: `uistyle.make_error_label`, one test, app-shell spec scenario.
- Out of scope: anything else about error display.
