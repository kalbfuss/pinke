# Proposal

## Why

In the CBS template editor, the toolbar action "Collapse all" freezes the
application for a long time on the built-in SIA BKP template (~900 entries):
building the set of collapsible nodes calls the storage once per entry, so
the action performs hundreds of full entry queries (measured ~16 s) before
the tree collapses. While frozen, the button appears to do nothing.

## What Changes

- `cbs_screens.CbsEntriesScreen.collapse_all`: derive the collapsible node
  keys from a single `entries_for_template` call (one storage query) instead
  of one query per entry; the unused `_has_children` helper is removed.
- Spec: cbs-hierarchy — the "Expand and collapse the entry tree" requirement
  gains that Collapse all / Expand all respond immediately even for large
  templates, with a scenario for a large template.
- Tests: a regression test in test_cbs_screens.py asserting that
  `collapse_all` reads the entries only once and still collapses every
  node with children.

## Capabilities

### Modified Capabilities
- `cbs-hierarchy`: tree expand/collapse actions stay responsive on large
  templates.

## Impact

- `src/pinke/cbs_screens.py` (`CbsEntriesScreen.collapse_all`)
- `openspec/specs/cbs-hierarchy/spec.md`
- `tests/test_cbs_screens.py`
