# Design

## Context

`cost_tree()` in `cbs.py` numbers an entry's direct items only when there
are several (`numbered = len(own) > 1`), using `f"{code}.{index:02d}"`; a
single item shows the plain code.

## Goals / Non-Goals

**Goals:** every line item assigned to a CBS entry is numbered
consecutively (starting at 1) and the table shows the number with two
digits — a single item displays `<code>.01`.

**Non-Goals:** changing the CBS code, storage order, or the entry codes;
the number is presentation-only (selection/edit use the item id).

## Decisions

1. **Drop the single-item special case:** the display list comprehension
   always appends `f"{code}.{index:02d}"` (enumerate start=1). The
   "single item keeps the plain code" spec scenario is replaced by
   "single item is numbered 01".

## Risks / Mitigations

- None beyond the display text; tests updated accordingly.
