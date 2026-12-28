# Proposal

## Why

Since the project root node was added, the user can collapse it manually.
When the root is collapsed, "Expand to Level x" (toolbar) no longer works:
`expand_to_level` only toggles entry nodes and never re-expands the root,
so with only the root row visible, choosing any level changes nothing.

## What Changes

- `ProjectDetailScreen.expand_to_level` always expands the project root
  node, so choosing a level >= 2 makes the rows below the root visible again.
  At level 1 only the root row is shown, as before.
- Regression test: collapse the root manually, then expand to a deeper level
  and assert the deeper rows are visible again.

## Capabilities

### Modified Capabilities
- `line-item-estimation`: "Expand the CBS hierarchy to a chosen level" gains
  a scenario for the manually collapsed project root.

## Impact

- `src/pinke/project_detail.py` (`expand_to_level`)
- `tests/test_project_detail.py` (regression test)
