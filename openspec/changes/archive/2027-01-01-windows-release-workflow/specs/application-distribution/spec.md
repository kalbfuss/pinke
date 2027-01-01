# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
