# Tasks

## 1. Release tag validation

- [x] 1.1 Add a build-only Python helper that reads the project version with `tomllib` and requires the exact `v<version>` tag; verify matching, mismatching, and malformed tags with functional tests in `tests/test_packaging.py`.

## 2. Official release workflow

- [x] 2.1 Add `.github/workflows/windows-release.yml` for `v*` tag pushes with SHA-256 checkout, Python x64, Inno Setup, the shared build and smoke scripts, and `contents: write`; verify all required stages with static workflow tests.
- [x] 2.2 Add installer filename validation against the tag, SHA-256 checksum generation, and publication through `gh release create` or `gh release upload --clobber` only after the smoke test; verify stage ordering, managed asset names, and the absence of publication before validation with static workflow tests.

## 3. Development workflow and documentation

- [x] 3.1 Keep the development workflow read-only with its unsigned 14-day test artifact and cover the distinction from official releases with static workflow tests.
- [x] 3.2 Document the tag-driven release process, version matching, checksum verification, unsigned SmartScreen warning, and clean-VM release check in `packaging/windows/README.md`; verify the guide contains the new commands and constraints.

## 4. Integration verification

- [x] 4.1 Run `tests/test_packaging.py`, `git diff --check`, and strict OpenSpec validation; verify all pass without unrelated changes.
- [x] 4.2 Run the full pytest suite exactly once before the implementation commit and record its result.

## Workflow follow-up

- Sync and archive `windows-release-workflow`, then validate the updated main specs.
- Create exactly one commit containing implementation, tests, documentation, spec sync, and archive; push it directly to `main` with the user's explicit approval.
- Monitor the development workflow triggered by the push. Do not create a tag or GitHub Release during implementation; report the release workflow as unrun until the user publishes a version tag.
