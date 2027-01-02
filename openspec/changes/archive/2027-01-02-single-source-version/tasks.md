# Tasks

## 1. Metadata-backed application version

- [x] 1.1 Replace the hardcoded `pinke.__version__` with installed distribution metadata and update `tests/test_entrypoint.py` to compare both values independently with `pyproject.toml`; verify `tests/test_entrypoint.py` passes.

## 2. Frozen distribution metadata

- [x] 2.1 Add pinke's own distribution metadata to `packaging/windows/pinke.spec` with `copy_metadata("pinke")`; verify the required import and data wiring with static tests in `tests/test_packaging.py`.

## 3. Installed version verification

- [x] 3.1 Add the running version to packaging self-test JSON and verify it in `tests/test_packaging_smoke.py`; run that module successfully.
- [x] 3.2 Extract the expected version from the installer filename in `packaging/windows/smoke.ps1` and reject a missing or different JSON version; verify the anchored parsing and comparison with static tests in `tests/test_packaging.py`.

## 4. Versioning documentation

- [x] 4.1 Document that only `pyproject.toml` is edited for a version change and that the editable package must be reinstalled afterward; verify the new instructions with `tests/test_packaging.py`.

## 5. Integration verification

- [x] 5.1 Run the affected entry-point, packaging, packaging-smoke, and main-window portability tests plus `git diff --check` and strict OpenSpec validation; verify all pass without unrelated changes.
- [x] 5.2 Run the full pytest suite exactly once before the implementation commit and record its result.

## Workflow follow-up

- Sync and archive `single-source-version`, then validate the updated main specs.
- Create exactly one commit containing implementation, tests, documentation, spec sync, and archive; push only after explicit delivery approval.
- Monitor the development Windows workflow, including the installed-EXE version check. Do not create a tag or GitHub Release during implementation.
