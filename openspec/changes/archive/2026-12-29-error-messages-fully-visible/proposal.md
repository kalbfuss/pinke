# Proposal: Make every error message fully visible, wrapping when needed

## Problem

Error labels already wrap (change `error-label-word-wrap`), but error and
warning texts shown in message boxes do not: `QMessageBox` text labels have
`wordWrap` off by default, so a long message — e.g. a German guard or
portability error — renders on a single line and overflows the dialog or the
screen, clipping the reason the user needs to read.

## Change

Install an application-wide event filter (in `uistyle.py`, activated by the
main window) that switches `wordWrap` on for the text labels of every
`QMessageBox` when the box is polished or shown. This covers all current and
future message boxes, including the statically created ones
(`QMessageBox.question`/`warning`/`information`), without changing how the
boxes are invoked.

## Scope

- In scope: message-box text labels (confirmations, warnings, errors,
  information), one filter class in `uistyle.py`, its installation in
  `MainWindow`, one test, an app-shell spec scenario.
- Out of scope: error labels (already wrap since `error-label-word-wrap`),
  dialog layouts, button rows.
