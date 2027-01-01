# Proposal

## Why

Users currently need Python and a source checkout to run pinke on Windows. A self-contained Windows installer will make the application installable on a clean Windows PC while preserving its localized UI, bundled examples, and per-user data behavior.

## What Changes

- Add resource resolution that works both from a source/editable checkout and from a frozen Windows application.
- Add a reproducible PyInstaller onedir build and an Inno Setup installer for Windows x64, including the application, Qt runtime, compiled translations, bundled examples, and license notices.
- Add local build documentation and a `windows-latest` GitHub Actions workflow that builds an unsigned installer artifact and runs functional smoke tests against the packaged application.
- Preserve the existing source installation and all current application behavior.

The initial installer is unsigned. Code signing, MSIX, Store distribution, auto-update, and installers for macOS or Linux are out of scope.

## Capabilities

### New Capabilities

- `application-distribution`: packaged resource loading, self-contained Windows installer creation, and automated validation of distributed artifacts.

### Modified Capabilities

None. Existing application, persistence, portability, and internationalization requirements remain unchanged.

## Impact

- Updates resource lookup in `src/pinke/i18n.py` and `src/pinke/storage_portability.py` without changing their public behavior in source installs.
- Adds Windows packaging scripts, a PyInstaller specification, an Inno Setup script, and functional packaging tests.
- Adds build-only tooling for PyInstaller and Inno Setup; runtime dependencies remain unchanged.
- Adds a dedicated Windows packaging workflow and installer artifact.
- Documents local Windows build and installation steps.
