# Design

## Context

`src/pinke/__init__.py` currently duplicates the version from `pyproject.toml`. The Windows build reads `__version__`, while release-tag validation reads `pyproject.toml`. The existing entry-point test compares the constant with installed metadata, but frozen packaging does not explicitly include pinke's distribution metadata. See `proposal.md` for motivation and the spec delta for required behavior.

## Goals / Non-Goals

**Goals:**
- Make `pyproject.toml` the only version file an editor must change.
- Preserve the displayed version in source and frozen execution.
- Verify the complete chain from project metadata to installer filename to installed EXE.

**Non-Goals:**
- No version-number bump, automatic tag creation, or new versioning scheme.
- No generated version module, new runtime dependency, or automatic update mechanism.
- No change to release signing or publication permissions.

## Decisions

### Read the installed distribution version
`src/pinke/__init__.py` will assign `__version__` using `importlib.metadata.version("pinke")`. Editable installs already generate these metadata from `pyproject.toml`, and `build.ps1` reinstalls the project before reading the version. Generating a `_version.py` file was rejected because it adds a generated source artifact; `setuptools-scm` was rejected because it adds a dependency and requires a different tag strategy.

### Bundle only pinke's own metadata
`pinke.spec` will add `copy_metadata("pinke")` to `datas`. This lets the frozen application resolve its own distribution version without hardcoding a version-dependent `.dist-info` path. Dependency metadata is unnecessary because only pinke's own version is queried.

### Compare the installed version with the installer filename
The packaging self-test JSON will include a top-level `version` from the running application. `smoke.ps1` will extract the expected version from the anchored `PinkeSetup-<version>-x64.exe` filename and reject missing, malformed, or different values after the functional self-test passes. This complements the existing release-tag and installer-filename gates instead of replacing them.

### Verify independently and in the installed artifact
The entry-point test will read the expected value directly from `pyproject.toml` and compare it with both `__version__` and installed metadata. Packaging tests will cover the JSON version and required metadata/spec/smoke wiring. The existing Windows workflow remains the final functional check because it launches the installed EXE.

## Risks / Trade-offs

- [Importing pinke without installed metadata raises PackageNotFoundError] → The supported source workflow remains an editable install; documentation will state that reinstalling is required after a version change.
- [Editable metadata can be stale after an edit] → `build.ps1` already reinstalls before building; developers must reinstall after changing `pyproject.toml`.
- [Frozen metadata can be omitted] → `copy_metadata("pinke")` and the installed-EXE smoke test are mandatory, not optional packaging hints.
- [Filename parsing can accept an unexpected name] → An anchored regex and an explicit failure cover malformed installer names.

## Migration Plan

Keep the current `0.1.0` value unchanged. Reinstall the editable package, run the focused and full tests, and build the Windows installer to verify frozen metadata. Future releases change only `pyproject.toml` before tagging. Rollback is a revert of this change; published version numbers and release assets are not rewritten.
