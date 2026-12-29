# Proposal: Remove bkp_seed.py — the example .pinke is the single source of the BKP data

## Problem

Since `examples-builtin-templates`, the SIA BKP content (917 entries with
titles, parent links, and types) lives in the exported container
`examples/cbs templates/SIA-BKP.pinke` and is imported on first start.
`src/pinke/bkp_seed.py` still duplicates exactly this data as a Python list and
is still imported at runtime by `storage_portability._builtin_additions` for
merge validation of built-in archives. Two sources of truth for the same
data can drift.

## Change

- Delete `src/pinke/bkp_seed.py`.
- `_builtin_additions` (storage_portability.py) no longer cross-checks against
  a bundled seed list. The local built-in row is the authoritative seed
  content (it was installed from the example archive): every archived entry
  whose code also exists locally must match it (description, parent code,
  type — type conflicts only when the archive carries a type), archived-only
  codes are user additions, and local-only codes are kept untouched (an
  older archive missing newer seed entries no longer conflicts; the local
  row wins).
- `cbs.py` docstring and `AGENTS.md` reference the example file instead of
  `bkp_seed.py`.
- Tests that asserted against `BKP_SEED_ENTRIES`/`bkp_entry_type` now read the
  canonical example container (`examples/cbs templates/SIA-BKP.pinke` via
  `read_container`) and assert the same facts (917 entries, hierarchy, type
  totals, representative groups, BKP catalog coverage). The "archive missing
  a seed entry" conflict case becomes a keep-local test.

## Scope

- In scope: deletion of `bkp_seed.py`, `_builtin_additions` rework, doc
  references, tests, spec wording (data-portability, cbs-template-management).
- Out of scope: the BKP content itself (unchanged, now solely in the .pinke),
  the pinke-bkp catalog workflow (still hand-maintained, now keyed off the
  example file's titles).
