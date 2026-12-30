# Tasks

- [x] 1. Rewrite the allocation rows of items 14-25 in
  `examples/projects/office-building.pinke` per design.md (project-level
  costs distributed 56/17/14/13 across the four subprojects, architect
  fee split per phase portion, acoustic planning wholly to Auditorium)
  with a one-off script using `pinke.portability`; verify by re-importing
  the examples into a fresh `Storage`.
- [x] 2. Extend the examples-import test in
  `tests/test_storage_portability.py`: every allocation row of the office
  building example names both a phase and a subproject.
- [x] 3. Run targeted tests
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage_portability.py tests/test_main_window_portability.py`).
- [x] 4. Run the full suite once
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`).
- [x] 5. Sync the spec delta into `openspec/specs/cbs-template-management/spec.md`
  (MODIFIED requirement, agent-driven merge) and archive the change.
- [x] 6. Commit everything in one commit referencing the change name.
