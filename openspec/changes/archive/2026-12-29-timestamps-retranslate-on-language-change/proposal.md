# Proposal: Reformat open detail-panel timestamps on language change

## Problem

When the interface language is switched while a project or CBS template
detail panel is open, the panel's labels retranslate, but the read-only
"Created" / "Last modified" values keep the old language's date-time format.

## Change

The detail panels remember the timestamps of the shown object and re-render
them (locale-formatted in the new active language) in `retranslate()`, so a
language switch immediately reformats them, like every other visible text.

## Scope

- In scope: `ProjectEditorPanel`, `CbsTemplateEditorPanel`, one regression
  test per panel, spec scenario.
- Out of scope: anything else about timestamp display.
