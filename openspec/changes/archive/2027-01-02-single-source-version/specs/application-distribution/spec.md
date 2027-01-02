# Spec Delta

## ADDED Requirements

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
