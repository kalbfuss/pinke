# Proposal

## Why

pinke currently publishes only a Windows installer, so Linux users have no portable release artifact. Every version release should offer the same validated, versioned distribution on Linux without requiring users to install Python or build from source.

## What Changes

- Add an Ubuntu 22.04 x86_64 PyInstaller and AppImage build with an AppDir, `AppRun`, desktop/MIME integration files, an application icon, and bundled package metadata.
- Share the existing manifest, license-notice, license-text, and PyInstaller-requirement files between Windows and Linux instead of maintaining duplicate copies; keep the Windows build covered by its existing CI.
- Pin and checksum-verify the AppImage build tool and produce `Pinke-<version>-x86_64.AppImage` plus a SHA-256 checksum.
- Run functional AppImage smoke tests with isolated Linux profiles, including resources, languages, project totals, restart persistence, import paths containing spaces, and the running-version/filename match.
- Refactor the tag-driven release into parallel Windows and Linux build jobs followed by one central publish job. Publish both platforms and all four managed assets only after every build and test succeeds.
- Document portable execution, FUSE and `--appimage-extract-and-run`, the Ubuntu baseline, optional desktop integration, and clean-machine release checks.

Automatic creation means a new AppImage on every version tag. Automatic updates on users' machines and AppImageUpdate integration are out of scope.

## Capabilities

### New Capabilities

- `linux-application-distribution`: portable Linux AppImage construction, per-user behavior, functional validation, and release publication.

### Modified Capabilities

- None. Existing Windows distribution requirements remain intact; the shared release gate becomes stricter by also requiring the new Linux capability.

## Impact

Affected areas are packaging scripts and license resources, Windows build references, a new Linux build/spec/smoke path, `.gitignore`, the tag-driven release workflow, tests, and packaging documentation. Build-only tools are pinned and verified; application runtime dependencies and the database schema remain unchanged.
