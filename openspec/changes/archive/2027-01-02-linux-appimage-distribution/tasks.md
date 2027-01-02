# Tasks

## 1. Shared packaging inputs

- [x] 1.1 Move the generic manifest generator, notice generator, requirements, and license texts into `packaging/shared`; update Windows build/spec/docs/test loading and verify the affected packaging tests pass without changing Windows behavior.

## 2. Linux AppImage build

- [x] 2.1 Add the Linux PyInstaller spec, AppDir staging, `AppRun`, application icon, and spec ignore exception; verify the staged layout and exact argument forwarding with functional fixture tests in `tests/test_linux_packaging.py`.
- [x] 2.2 Add `packaging/linux/build.sh` with an isolated venv, shared requirements, metadata/notices, exact output naming, and a pinned SHA-256-verified appimagetool download; verify tool pinning, checksum enforcement, and output wiring with static tests.

## 3. AppImage functional validation

- [x] 3.1 Add a real `.pinke` import check whose path contains spaces to the packaged self-test and verify it with `tests/test_packaging_smoke.py` and the existing portability tests.
- [x] 3.2 Add `packaging/linux/smoke.sh` with isolated XDG/profile directories, `--appimage-extract-and-run`, JSON status/version validation, and exact AppImage filename matching; verify its wiring and failure gates with static and functional tests.

## 4. Central multi-platform release

- [x] 4.1 Replace the Windows-only tag workflow with `release.yml` containing parallel Windows/Linux build jobs and a central publish job that needs both, downloads both artifacts, generates both checksums, and manages exactly four release assets; verify job ordering, tag-only publication, manual no-publish behavior, and least-privilege permissions with static workflow tests.

## 5. Documentation

- [x] 5.1 Add Linux build/run/smoke documentation and update shared Windows/release documentation for the new paths, Ubuntu baseline, FUSE fallback, four release assets, optional desktop integration, and clean-machine checks; verify the documented commands and constraints with packaging tests.

## 6. Integration verification

- [x] 6.1 Run all affected packaging, Linux packaging, entry-point, CLI, portability, and packaging-smoke tests plus `git diff --check` and strict OpenSpec validation; verify all pass without unrelated changes.
- [x] 6.2 Run the full pytest suite exactly once before the implementation commit and record its result: 838 passed in 58.54s.

## Workflow follow-up

- Sync and archive `linux-appimage-distribution`, then validate all main specs including the new Linux capability.
- Create exactly one commit containing implementation, tests, documentation, spec sync, and archive; push only after explicit delivery approval.
- Monitor the development Windows workflow and manually dispatch `release.yml` on `main` to test both build jobs while confirming that publication is skipped. Do not create a tag or GitHub Release during implementation.
