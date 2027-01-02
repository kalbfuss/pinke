# linux-application-distribution Specification

## Purpose

Lets users run pinke on Linux from a portable AppImage without Python or a source checkout while preserving bundled resources, version reporting, import behavior, and per-user data.

## Requirements

### Requirement: Build a self-contained Linux AppImage
The distribution SHALL provide an x86_64 AppImage for Ubuntu 22.04 and later compatible Linux systems, containing the application, Python/Qt runtime, resources, license notices, and package metadata without requiring Python or a source checkout.

#### Scenario: Start on a clean Linux machine
- **WHEN** a user runs the AppImage on a supported clean Linux x86_64 desktop without Python installed
- **THEN** pinke starts with its bundled runtime, compiled catalogs, examples, and license notices available

#### Scenario: Assemble desktop integration resources
- **WHEN** the AppDir is assembled
- **THEN** it contains `AppRun`, the desktop entry, MIME definition, and application icon at their standard AppDir paths

#### Scenario: Required bundled resource is missing
- **WHEN** a required catalog, example, metadata file, or license notice is missing or unreadable
- **THEN** startup or packaging validation reports a clear error instead of silently starting with incomplete content

### Requirement: Preserve Linux per-user data and import arguments
AppImage execution SHALL preserve the existing Linux per-user database and settings and SHALL pass import paths to the application without shell reinterpretation.

#### Scenario: Restart or replace the AppImage
- **WHEN** a user restarts pinke or replaces the AppImage with a newer version
- **THEN** projects, computed data, and settings remain available from the same per-user locations

#### Scenario: Import a path containing spaces
- **WHEN** a user opens a `.pinke` file whose path contains spaces through the AppImage
- **THEN** the complete path reaches the import coordinator as one unchanged argument

### Requirement: Validate packaged behavior and version
AppImage validation SHALL execute the packaged application and verify bundled resources, languages, computed project data, restart persistence, and equality between the running version and AppImage filename.

#### Scenario: Functional AppImage smoke test passes
- **WHEN** the packaged application completes its isolated smoke test
- **THEN** resources, German and English, project totals, restart persistence, and the running-version/filename match are verified

#### Scenario: Packaged version is missing or mismatched
- **WHEN** package metadata is unavailable or the running version differs from the AppImage filename
- **THEN** startup or the AppImage smoke test fails and release publication remains blocked

### Requirement: Publish AppImage with every release
Release automation SHALL build and validate the AppImage for every version tag and SHALL publish it with its SHA-256 checksum only after all platform release jobs succeed.

#### Scenario: Version tag triggers both platform builds
- **WHEN** an authorized user pushes a valid version tag
- **THEN** Windows and Linux release jobs start and produce their respective validated artifacts

#### Scenario: All platform jobs succeed
- **WHEN** the Windows and Linux build and test jobs all succeed
- **THEN** the central publish job adds the Windows installer, AppImage, and both checksums to the matching GitHub Release

#### Scenario: Any platform job fails
- **WHEN** either platform build or test fails
- **THEN** the central publish job does not create or update release assets
