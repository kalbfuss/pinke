# Proposal

## Why

The application version is currently maintained both in `pyproject.toml` and in `src/pinke/__init__.py`. Tests and release gates can detect drift, but users still have to update two files manually, and a frozen application needs explicit access to the package metadata.

## What Changes

- Derive `pinke.__version__` from the installed distribution metadata instead of maintaining a second version constant.
- Include pinke's distribution metadata in the PyInstaller onedir output.
- Report the running application version in packaging self-test JSON and compare it with the version in the installer filename during installed-artifact smoke tests.
- Update version tests and release documentation so `pyproject.toml` is the only file editors must change for a new version.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `application-distribution`: add a requirement that application, installer, and packaged self-test versions come from one project-metadata source and remain equal in frozen execution.

## Impact

Affected files are `src/pinke/__init__.py`, `src/pinke/packaging_smoke.py`, `packaging/windows/pinke.spec`, `packaging/windows/smoke.ps1`, their tests, and packaging documentation. PyInstaller remains the only added build-tool usage; no new package dependency or runtime API is introduced. Source and frozen execution use the project's existing installed-package model.
