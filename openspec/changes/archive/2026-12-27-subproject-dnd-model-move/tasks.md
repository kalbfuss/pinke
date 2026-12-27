# Tasks

- [x] 1. `ui_trees.py`: `ReorderableTree.dropEvent` routes drops through `model().dropMimeData(..., QModelIndex())` (root parent, computed row); `reordered` emitted on model `rowsRemoved`/`rowsMoved`.
- [x] 2. `tests/test_overview.py`: regression test emulates drop + startDrag source removal; targeted subproject tests and full suite 403 passed.
- [x] 3. Sync delta spec into `openspec/specs/project-management/spec.md`, validate, archive, one commit.
