# application-distribution Specification

## Purpose

Lets users install and run pinke on Windows without Python or a source checkout while preserving bundled resources, localized behavior, and per-user data.

## Requirements

### Requirement: Load bundled resources in every distribution
The system SHALL resolve compiled translation catalogs and bundled example containers in both source and frozen Windows executions. A frozen distribution SHALL include every resource required for localized startup and first-start example imports.

#### Scenario: Source checkout keeps existing resources
- **WHEN** pinke runs from a source or editable checkout
- **THEN** the existing repository catalogs and example containers are used without behavior changes

#### Scenario: Frozen application starts with a fresh profile
- **WHEN** the packaged Windows application starts with a fresh per-user profile
- **THEN** German and English catalogs are available and the bundled template and project examples are imported into their Examples folders

#### Scenario: Required frozen resource is missing
- **WHEN** a required catalog or example container is missing or unreadable in the frozen distribution
- **THEN** startup reports a clear localized packaging error instead of silently starting with incomplete bundled data

### Requirement: Install a self-contained Windows application
The distribution SHALL provide a Windows x64 installer that installs a runnable pinke application and its required runtime and resources without requiring Python or a source checkout on the target machine.

#### Scenario: Install on a clean Windows machine
- **WHEN** a user runs the installer on Windows 10 or Windows 11 x64 without Python installed
- **THEN** pinke is installed with its required runtime and can be launched from the created Start menu shortcut

#### Scenario: Launch outside the build checkout
- **WHEN** the installed application is launched outside the source checkout
- **THEN** the project list opens and packaged resources remain available

### Requirement: Preserve per-user data across installer lifecycle
Installer operation SHALL keep the SQLite database and application settings in the existing per-user application-data location rather than in the program installation directory.

#### Scenario: Restart after installation
- **WHEN** a user creates a project and restarts the installed application
- **THEN** the project and its computed data remain available from the same per-user database

#### Scenario: Uninstall and reinstall
- **WHEN** a user uninstalls and later reinstalls pinke on the same Windows profile
- **THEN** program files and shortcuts are removed or recreated while the existing per-user database and settings are preserved

### Requirement: Build distributable artifacts automatically
The project SHALL provide automated Windows distribution builds for pull requests, pushes to `main`, and manual dispatch. Every successful development run SHALL upload the resulting unsigned Windows installer as a short-lived test artifact rather than an official release asset.

#### Scenario: Pull request produces an installer
- **WHEN** a pull request changes application or packaging files
- **THEN** the Windows build completes and its unsigned installer artifact is attached to the run

#### Scenario: Main push produces a test installer
- **WHEN** a push to `main` changes application or packaging files
- **THEN** the Windows build completes and its unsigned installer is attached only as a test artifact

#### Scenario: Manual distribution build
- **WHEN** an authorized user manually dispatches the distribution build
- **THEN** the same versioned installer artifact is produced without requiring a local Windows machine

### Requirement: Validate release version tags
Release automation SHALL refuse to build an official Windows installer when the version tag does not exactly match the project version.

#### Scenario: Matching version tag
- **WHEN** a tag consists of `v` followed by the exact project version
- **THEN** release automation accepts the tag and continues with the Windows build

#### Scenario: Mismatched version tag
- **WHEN** a version tag differs from the project version or has an invalid format
- **THEN** release automation stops before building or publishing release assets

### Requirement: Gate official releases on packaged validation
Official release automation SHALL complete the installer build and installed-application smoke tests before publishing release assets.

#### Scenario: Validated release candidate
- **WHEN** the installer build and installed-application smoke tests succeed for a valid version tag
- **THEN** release automation permits publication of the official release assets

#### Scenario: Failed release candidate
- **WHEN** the installer build or an installed-application smoke test fails
- **THEN** release automation stops without publishing or updating release assets

### Requirement: Publish versioned release assets
Official release automation SHALL publish the versioned Windows installer and its SHA-256 checksum to the GitHub Release matching the validated version tag.

#### Scenario: New official release
- **WHEN** a validated release candidate has no corresponding GitHub Release
- **THEN** automation creates the matching release with the installer and checksum attached

#### Scenario: Existing official release
- **WHEN** a validated release candidate already has a corresponding GitHub Release
- **THEN** automation adds the installer and checksum without replacing unrelated release assets

### Requirement: Use one version throughout distribution
The distribution SHALL derive application, installer, and packaged self-test versions from the same project metadata and SHALL reject a packaged version that differs from the installer filename.

#### Scenario: Project version changes
- **WHEN** the project version changes in `pyproject.toml` and the package is rebuilt or reinstalled
- **THEN** the application, installer filename, and packaged self-test use the new value without editing a second version constant

#### Scenario: Matching frozen version
- **WHEN** the installed application reports its version during the packaged smoke test
- **THEN** the reported version equals the version in the installer filename and the smoke test passes

#### Scenario: Missing or mismatched packaged version
- **WHEN** packaged version metadata is unavailable or the reported version differs from the installer filename
- **THEN** startup or the installed smoke test fails and official release assets are not published

### Requirement: Validate the packaged application functionally
Distribution validation SHALL run functional smoke tests against the installed packaged application rather than only against the Python source.

#### Scenario: Fresh-profile packaged smoke test
- **WHEN** the installed application starts with an isolated fresh profile outside the source checkout
- **THEN** the project list opens, the built-in template and example projects exist, and switching between German and English changes the visible interface language

#### Scenario: Packaged data persists across restarts
- **WHEN** the smoke test creates a project with a computable total and relaunches the installed application with the same profile
- **THEN** the project and its computed total are loaded from the per-user database
