# Tasks

## 1. Extend the example container

- [x] 1.1 Rewrite `examples/projects/production-building.pinke` with a one-off script (`read_container` → append phases Planung/Überbrückung/Ausführung, subprojects Grundausbau/Synthese/Aufreinigung/Isolation, and the allocation rows per the design → `write_container`); verify by re-reading the container that the diff against the original contains only additions (phases, subprojects, allocations) and no modified or removed fields

## 2. Verify the result

- [x] 2.1 Re-import the examples into a fresh `Storage` and assert: phases and subprojects exist in order; every allocation names both a phase and a subproject; allocation quantities sum to each item's quantity; (phase, subproject) pairs are unique per item; the "Planung" and "Überbrückung" phases touch only `indirect` items; no example item resolves to a missing or non-leaf entry
- [x] 2.2 Assert the project total is unchanged (18'570'000 CHF) and the cost summary shows the expected phase/subproject breakdown (fees split 60/20/20 across the three phases)

## 3. Regression guard

- [x] 3.1 Extend `test_install_examples_imports_into_examples_folders` in `tests/test_storage_portability.py` with the production building invariants (phases, subprojects, complete allocations, planning and bridging phases carrying only indirect costs); run the module targeted (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage_portability.py`)

## 4. Full suite

- [x] 4.1 Run the full suite exactly once (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`) before committing

## Workflow follow-up

- Manually merge the MODIFIED delta into `openspec/specs/cbs-template-management/spec.md` (updated requirement text plus the "Production building example shows phases and subprojects" scenario), then archive the change to `openspec/changes/archive/2026-12-30-update-production-building-example/`
- Create exactly one commit covering implementation, test, spec sync, and archive, with the Mistral Vibe heredoc trailer
