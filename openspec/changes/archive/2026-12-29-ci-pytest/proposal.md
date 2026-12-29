# Proposal

## Why

The repository currently has no automated CI checks, so regressions can reach `main` without the full pytest suite being run on an independent runner. A minimal GitHub Actions workflow will make test results visible on every pull request.

## What Changes

- Add a GitHub Actions workflow that runs on pull requests, pushes to `main`, and manual dispatch.
- Run the complete pytest suite on `ubuntu-latest` with Python 3.12.
- Install the project with its existing `test` extra and run Qt tests with the offscreen platform.
- Leave application code, runtime dependencies, deployment, and branch protection unchanged.

## Capabilities

### New Capabilities

None. This is a tooling-only change and declares `skip_specs: true`.

### Modified Capabilities

None.

## Impact

- Adds `.github/workflows/tests.yml`.
- Uses GitHub Actions and the existing Python test dependencies.
- Does not affect the pinke application, its public APIs, or its runtime dependencies.
