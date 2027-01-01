# Proposal

## Why

The current workflow treats every successful build as a short-lived, unsigned artifact, so users cannot identify a permanent official installer for a particular version. Official distribution needs a deliberate version boundary without giving up early packaging validation during development.

## What Changes

- Keep the existing pull request, `main`, and manual workflow for unsigned, short-lived test installers.
- Add one reusable tag-driven release workflow for all Windows versions rather than a workflow per release.
- Validate that each `v<version>` tag matches the project version before building.
- Run the same installer build and installed-application smoke tests before publishing anything.
- Publish the versioned installer and its SHA-256 checksum to the matching GitHub Release only after all checks pass.
- Document the release process and keep actual code signing out of scope until a signing provider is selected; releases remain explicitly unsigned in this change.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `application-distribution`: distinguish development artifacts from official release assets and define tag validation, release gating, and checksum publication.

## Impact

Affected files are the GitHub Actions workflows, Windows packaging documentation, a small build-only release-tag validator, and their tests. The release workflow needs `contents: write`; the development workflow remains read-only. No application runtime API, database schema, or runtime dependency changes.
