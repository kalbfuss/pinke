# Tasks

- [x] 1. Generate `examples/projects/office-building.pinke` from the existing
  container with a one-off script using `pinke.portability` (rename project to
  "Bürogebäude", extend description, add phases "Planung"/"Ausführung",
  subprojects "Grundausbau"/"Büros"/"Kantine"/"Auditorium", allocations for
  all items, new items 18-29 per design.md); delete
  `examples/projects/office-building-with-canteen.pinke`.
- [x] 2. Verify the new container round-trips: `read_container` validates it,
  and importing it into a fresh `Storage` yields the expected phases,
  subprojects, items, and allocations.
- [x] 3. Update `tests/test_storage_portability.py` and
  `tests/test_main_window_portability.py`: project name "Bürogebäude mit
  Kantine" → "Bürogebäude"; extend the examples-import test with assertions
  on the office building example's phases, subprojects, and allocations.
- [x] 4. Run targeted tests
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage_portability.py tests/test_main_window_portability.py`).
- [x] 5. Run the full suite once
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`).
- [x] 6. Sync the spec delta into `openspec/specs/cbs-template-management/spec.md`
  (MODIFIED requirement, agent-driven merge) and archive the change.
- [x] 7. Commit everything in one commit referencing the change name.
