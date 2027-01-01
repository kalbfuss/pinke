# Tasks

## 1. Shared resource resolution

- [x] 1.1 Add the Qt-free resource resolver for source and frozen roots, locale/example lookup, and resource-manifest validation; cover source compatibility, frozen lookup, and missing entries in `tests/test_resources.py` and run that module successfully.
- [x] 1.2 Integrate the resolver with `i18n.py`, `default_examples_dir()`, and frozen startup error handling; add delegation and missing-resource tests and run `tests/test_resources.py tests/test_i18n.py tests/test_storage_portability.py tests/test_main_window.py` successfully.

## 2. Installed-application self-test

- [x] 2.1 Add mutually exclusive `--self-test RESULT_JSON` and optional `--profile PATH` CLI parsing while preserving normal and import launches; extend `tests/test_cli.py` and relevant main-window tests and run them successfully.
- [x] 2.2 Implement the offscreen, isolated-profile self-test using existing storage APIs, language checks, an idempotent marker project, restart persistence, JSON results, and failure exit codes; add functional tests in `tests/test_packaging_smoke.py` and run them successfully.

## 3. Windows build and installer

- [x] 3.1 Add pinned build requirements, resource-manifest generation, `packaging/windows/pinke.spec`, and the narrow `.gitignore` exception; run a manifest test proving every compiled catalog and `.pinke` example is included and run `git diff --check`.
- [x] 3.2 Add the per-user x64 Inno Setup script and versioned PowerShell build entry point; add static packaging checks for installer architecture, install location, versioned output, shortcuts, and build-script wiring, then run those checks successfully.
- [x] 3.3 Add third-party notice generation and `packaging/windows/README.md` with local build/install/uninstall commands, unsigned SmartScreen guidance, and the clean-Windows release checklist; run the generator and verify its output and the documented commands against the build scripts.

## 4. Windows CI

- [x] 4.1 Add `.github/workflows/windows-installer.yml` with the approved triggers, path filters, explicit head-SHA checkout, pinned Python/Inno Setup, build, and artifact upload steps; run structural workflow validation and `git diff --check`.
- [x] 4.2 Add the PowerShell installed-artifact smoke driver for silent install, JSON self-test, uninstall/reinstall with a reused profile, and shortcut/data assertions; add static wiring checks and run them successfully before the real Windows run.

## 5. Final verification

- [x] 5.1 Run all affected targeted modules, then exactly one full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`, and strict OpenSpec validation; record the targeted, full-suite, and spec results.

## Workflow follow-up

- Sync and archive the new `application-distribution` spec with the completed change.
- Commit and push the archived change directly to `main` as explicitly requested, without opening a pull request, and monitor the real `windows-latest` build until it produces the unsigned setup artifact and passes the installed-EXE smoke tests.
- Download and inspect the produced installer artifact and report its exact name and CI result.
- Before release, perform and record the manual clean Windows 10/11 x64 VM check without Python or a source checkout; if that host is unavailable, report the check as unrun rather than claiming it passed.
