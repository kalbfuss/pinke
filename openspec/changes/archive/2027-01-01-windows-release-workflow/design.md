# Design

## Context

The existing development workflow already contains the Windows checkout, Python, Inno Setup, build, smoke-test, and artifact-upload steps. Both workflows can call the same packaging scripts, but only the release workflow may receive `contents: write` and future signing credentials. The repository uses SHA-256 Git object IDs, so both checkouts must retain the existing `init.defaultObjectFormat=sha256` setting. See `proposal.md` for motivation and the spec delta for required behavior.

## Goals / Non-Goals

**Goals:**
- Use two top-level workflows in total: development and release.
- Trigger every official release from a `v*` tag and publish only after functional validation.
- Reuse the existing build and smoke scripts without duplicating their logic.
- Produce a standard SHA-256 checksum beside each official installer.

**Non-Goals:**
- No code-signing provider integration or signing credentials in this change.
- No automatic in-application updater.
- No automated clean-Windows-VM test or per-release workflow files.
- No change to runtime dependencies, application code, or database schema.

## Decisions

### Use a tag push rather than a published-release event
A `push` trigger for `v*` tags starts validation before any release is published. A `release: published` trigger was rejected because the release can already be visible when its build fails. The workflow creates a missing GitHub Release after validation or uploads the two managed assets to an existing matching release.

### Separate development and release permissions
A dedicated release workflow keeps the development workflow read-only and isolates `contents: write` plus future signing secrets. A single conditional workflow was rejected because it would give every development run access to the same workflow definition and secrets context.

### Validate tags with a small Python helper
A build-only helper reads `pyproject.toml` with the Python 3.12 standard-library `tomllib` module and requires the exact tag `v<project.version>`. This avoids new dependencies and fragile YAML or PowerShell parsing. Functional tests cover matching, mismatching, and malformed tags.

### Validate the built asset version as well as the tag
The tag helper reads `pyproject.toml`, while the existing build script reads `pinke.__version__`. Before checksum generation or publication, the release workflow must therefore find exactly one installer named `PinkeSetup-<tag-version>-x64.exe`. This prevents drift between the two version sources from publishing an installer under the wrong release tag.

### Share scripts while keeping workflow scaffolding explicit
Both workflows call `build.ps1` and `smoke.ps1`. Reusable-workflow outputs and cross-workflow artifact passing were rejected as unnecessary complexity for two Windows jobs. Static workflow tests will guard required triggers, permissions, checkout, validation, and publication steps.

### Publish checksums and managed assets idempotently
Git Bash provides `sha256sum`, producing the conventional `<hash>  <filename>` format. `gh release create` creates a missing release with generated notes. For an existing release, `gh release upload --clobber` replaces only the same installer and checksum filenames managed by this workflow, allowing safe reruns without touching unrelated assets.

### Keep development artifacts unchanged
The existing 14-day unsigned development artifact remains unchanged. Official installers are release assets and do not depend on Actions artifact retention.

## Risks / Trade-offs

- [A tag can point to an unexpected version] → Exact tag/project-version validation stops before the build; protected tags remain recommended.
- [A publish step can fail after partial completion] → Existing releases accept only the two managed filenames with `--clobber`, so a rerun can complete them without affecting unrelated assets.
- [Unsigned releases can still trigger SmartScreen] → Documentation and release automation retain the unsigned warning and publish a checksum; provider-specific signing remains a follow-up.
- [Duplicated workflow scaffolding can drift] → Shared packaging scripts and static tests cover the required checkout, build, test, and publication stages in both workflows.

## Migration Plan

Merge the development and release workflows together. Existing development artifacts remain available until their current retention expires; no historical release is created retroactively. The next matching `v*` tag uses the release workflow. Rollback consists of reverting the workflow commit while leaving already published releases and tags intact.
