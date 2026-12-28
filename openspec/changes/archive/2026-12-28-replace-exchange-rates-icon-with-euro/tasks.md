# Tasks

## 1. Test environment

- [x] 1.1 Ensure `.venv` exists with pinke installed editable including test dependencies (`python3 -m venv .venv` followed by `.venv/bin/pip install -e '.[test]'` when missing), and verify the environment with `.venv/bin/python -m pytest --version`.

## 2. Euro toolbar icon

- [x] 2.1 In `src/pinke/app.py`, replace `CURRENCY_GLYPH` U+00A4 (¤) with U+20AC (€) and update its comment, leaving the Exchange rates action wiring unchanged; verify by opening a project detail tab that the action shows €, retains its existing tooltip, icon size, position, and click target, and still opens the exchange-rates dialog.
- [x] 2.2 Run `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_exchange_rates.py` and confirm the existing functional action and dialog tests pass; do not add an icon-only visual test.

## 3. Integration verification

- [x] 3.1 Before committing, run exactly one full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass.

## Workflow follow-up

- Sync the `app-shell` spec and archive this change after implementation and verification.
- Commit the implementation, spec sync, and archive together in exactly one commit referencing `replace-exchange-rates-icon-with-euro`.
