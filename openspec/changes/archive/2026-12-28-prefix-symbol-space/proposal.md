# Proposal

## Why

A currency symbol configured as prefix is currently rendered without a space
between symbol and amount ("$100"). It must be separated by a space
("$ 100"), like every other symbol/code placement.

## What Changes

- `models.format_amount`: a prefix token (symbol or code fallback) is always
  joined to the amount with a space; the suffix branch is unchanged.
- Spec: currencies — the "Format cost figures with the project's currency"
  requirement states the space separation, and the prefix scenario reads
  "$ <amount>".
- Tests: the prefix expectations in test_models, test_overview, and
  test_project_detail change from "$100"/"$50" to "$ 100"/"$ 50".

## Capabilities

### Modified Capabilities
- `currencies`: prefix currency symbols are separated from the amount by a
  space.

## Impact

- `src/pinke/models.py` (`format_amount`)
- `openspec/specs/currencies/spec.md`
- `tests/test_models.py`, `tests/test_overview.py`, `tests/test_project_detail.py`
