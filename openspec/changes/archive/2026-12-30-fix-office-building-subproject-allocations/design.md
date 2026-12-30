# Design

## Context

See proposal.md. In `examples/projects/office-building.pinke` the line
items 14-25 (fees, site setup, construction-period ancillary costs,
reserves) currently have allocation rows with a phase but no subproject.
The model allows a null subproject, so the data is valid but leaves the
amounts unassigned in the subproject breakdown.

## Goals / Non-Goals

- Goals: every allocation row of the example names both a phase and a
  subproject; allocation quantities still sum to each item's quantity;
  the "Planung" phase still carries only indirect costs.
- Non-Goals: no code changes, no changes to quantities, prices, codes,
  phases, or subprojects, no changes to the other example projects.

## Decisions

### Allocation key for project-level costs

Project-level indirect costs and reserves benefit all four subprojects,
so they are distributed by an allocation key derived from the
subprojects' direct-cost shares (computed from the example's direct
construction costs): Grundausbau 3'108'100 / Büros 962'600 / Kantine
739'650 / Auditorium 709'200 of 5'519'550 total, rounded to
**56% / 17% / 14% / 13%** (sums to 100%).

- Items wholly in one phase (15, 16, 17, 18, 19, 20, 21, 22, 23, 24)
  get four rows: 0.56 / 0.17 / 0.14 / 0.13 of their quantity per
  subproject, each with the item's phase.
- The architect fee (14) keeps its 0.8 Planung / 0.2 Ausführung split;
  each portion is distributed with the same key, giving eight rows with
  unique (phase, subproject) pairs: Planung 0.45 / 0.14 / 0.11 / 0.10
  and Ausführung 0.11 / 0.03 / 0.03 / 0.03 (per-portion sums 0.8 and
  0.2, overall key again 0.56 / 0.17 / 0.14 / 0.13).
- The acoustic planning fee (25, "Akustikplanung Auditorium") exists
  for the auditorium only, so it is assigned wholly to the "Auditorium"
  subproject instead of the key.
- Alternatives considered: (a) assigning each project-level item wholly
  to one subproject — rejected, no single subproject honestly carries
  project-level costs; (b) a null subproject (status quo) — rejected,
  that is the reported bug.

### Verification

A one-off script rewrites the allocation rows with the app's own codec
(`read_container` / `write_container`) and re-imports the examples into
a fresh `Storage`, asserting that every allocation names both a phase
and a subproject, quantities still sum to the item quantity, and the
"Planung" phase still touches only BKP-`indirect` items.

## Risks / Trade-offs

- [Key-based distribution is an approximation] → Mitigation: the key is
  derived from the example's own direct-cost shares and documented here
  and in the spec scenario.

## Migration Plan

Not applicable (bundled example data, imported only on first start with
an empty database).

## Open Questions

None.
