# Design

## Context

`cost_tree()` in `cbs.py` numbers the direct line items of an entry with
several items as `f"{code}.{index}"` (1-based), producing `011.1`, `011.2`.

## Goals / Non-Goals

**Goals:** the first item of an entry is numbered `01`, further items ascend
(`02`, `03`, ...), formatted as two digits (`<code>.01`).

**Non-Goals:** changing the CBS code itself, the storage order, the
single-item plain code, or the entry codes of the template.

## Decisions

1. **One-line format change:** `f"{code}.{index:02d}"` in `cost_tree()` —
   zero-padded to two digits, still 1-based so the first item is `01`.
   Beyond 99 items the format naturally grows (`100`), which stays
   unambiguous.
2. Tests updated to the new expected display codes; the spec scenario
   "Numbering duplicate codes" updated.

## Risks / Mitigations

- None: the display code is presentation-only; storage and selection use
  the item id, unaffected.
