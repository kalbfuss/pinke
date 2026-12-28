# Tasks

## 1. Single-page icon renderer

- [x] 1.1 Add `make_page_with_plus_icon(size=32)` to `src/pinke/ui_helpers.py`, drawing one white page with a dark, centered plus badge and leaving `make_pages_icon` unchanged; verify with temporary Qt renders at 32×32 and 24×24 under light and dark palettes that exactly one page and the plus are visible without clipping.

## 2. Toolbar wiring and UI smoke verification

- [x] 2.1 Import the new helper in `src/pinke/app.py` and use it only for Add project and Add item; verify in an offscreen smoke test that both action icons pixel-match, their tooltips, positions, click targets, and creation panels are unchanged, and New folder, Copy, and Duplicate pixel-match their pre-change renderings.

## 3. Targeted functional verification

- [x] 3.1 Run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_overview.py tests/test_project_detail.py` and confirm all tests pass; do not add icon-only visual tests.

## 4. Integration verification

- [x] 4.1 Before committing, run exactly one full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass.

## Workflow follow-up

- Sync the `app-shell` spec and archive this change after implementation and verification.
- Commit the implementation, spec sync, and archive together in exactly one commit referencing `document-icons-for-add-actions`.
