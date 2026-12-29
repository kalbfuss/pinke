# Tasks

## 1. GitHub Actions workflow

- [x] 1.1 Add `.github/workflows/tests.yml` with the approved triggers and single Ubuntu/Python 3.12 pytest job, then verify the checkout, setup-python, editable test-extra install, offscreen Qt environment, and full-suite steps are present and `git diff --check` passes.

## Workflow follow-up

- Archive the tooling-only change without syncing specs because `skip_specs` is set.
- Commit and push the archived change, open a draft pull request, and verify that GitHub recognizes the workflow.
- Monitor the resulting Actions run and report its full-suite result; investigate any evidence-backed failure before changing the workflow.
