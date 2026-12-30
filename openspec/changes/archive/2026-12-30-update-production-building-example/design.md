# Design

## Context

See proposal.md. The example container is a ZIP payload behind an 18-byte
header, read and written with the app's own codec (`pinke.portability`
`read_container` / `write_container`), the same workflow the previous
example changes used. The project package references the built-in SIA BKP
template by UUID and does not embed it. The project currently has 22 line
items (keys 18-39), no phases, no subprojects, and no allocations; the
project total is 18'570'000 CHF. The import maps file-local phase and
subproject keys to database IDs and creates allocation rows from
`phase_key`/`subproject_key` references; the model invariant is that a line
item's quantity equals the sum of its allocation quantities, and each
(phase, subproject) pair is unique per item.

## Goals / Non-Goals

**Goals:**
- The example demonstrates a three-phase, four-subproject cost breakdown
  with every allocation naming both a phase and a subproject.
- All existing item data (keys, codes, descriptions, quantities, prices,
  units, totals) stays unchanged; the project total stays 18'570'000 CHF.
- The "Planung" and "Überbrückung" phases carry only indirect costs (the
  fee items), mirroring the office building example's planning-phase
  invariant.

**Non-Goals:**
- No application code changes, no container-format changes.
- No changes to the other two example projects or the SIA BKP template.
- No new line items, no changed quantities or prices, no description
  changes.

## Decisions

### Phases and subprojects

File-local keys and positions follow the user's order: phases Planung (key
1, position 0), Überbrückung (key 2, position 1), Ausführung (key 3,
position 2); subprojects Grundausbau (key 1, position 0), Synthese (key 2,
position 1), Aufreinigung (key 3, position 2), Isolation (key 4, position
3). Descriptions stay empty, as in the office building example.

### Area items assigned directly (phase Ausführung)

Per the user's answers: Syntheseanlagen (key 27) and Tanklager (key 30) →
Synthese; HPLC-Analytik (key 28) and Aufreinigung (key 29) → Aufreinigung;
Lagerflächen (key 31) → Grundausbau. Garderobeneinrichtungen (key 32) and
Büroarbeitsplätze (key 33) are also assigned to Grundausbau (assumption:
changing rooms and offices are base-buildout infrastructure; the user did
not classify them). Each gets one allocation row with the full quantity.

### Shared trades distributed by an equal 25/25/25/25 key

The twelve shared trade items (keys 18-26, 34-36; 12'929'000 CHF) are
split across all four subprojects with 0.25 of the quantity each, all in
phase Ausführung. The user approved key-based distribution "across all four
subprojects" but cancelled the follow-up question about the concrete key;
the equal key is the simplest choice that gives every subproject a share
(the area-cost alternative would have left Isolation, which has no directly
assigned items, at 0%). This is the one assumption of this change and is
easy to adjust later. Quantities stay exact in Decimal arithmetic (e.g.
1450 m2 x 0.25 = 362.5).

### Fee items split 60/20/20 across phases, then by the same key

Per the user's choice, Architekt (key 37, 1'150'000) and HLK-Ingenieur
(key 38, 620'000) are split 0.6 Planung / 0.2 Überbrückung / 0.2
Ausführung; each phase portion is distributed across the four subprojects
with 0.25 each, giving twelve allocation rows per fee item (unique
phase/subproject pairs, quantities summing to 1). Reserves (key 39,
450'000) go wholly to Ausführung, distributed 0.25 per subproject. Both
fee codes (291, 294) are BKP `indirect`, so Planung and Überbrückung carry
only indirect costs.

### One-off rewrite script instead of a committed generator

A throwaway script reads the container, appends the phases, subprojects,
and allocation rows, and writes the container back with `write_container`.
Alternatives considered: (a) import into a temporary `Storage`, update via
the storage API, and re-export — rejected because re-export renumbers
file-local keys and rewrites timestamps; (b) hand-editing the ZIP payload —
rejected as error-prone. The rewrite is verified by re-reading the written
container and diffing every field against the original: only additions
(phases, subprojects, allocations) are allowed, no modifications or
removals.

## Risks / Trade-offs

- [Equal 25/25/25/25 key is an assumption] → Mitigation: documented here
  and in the commit message; flagged to the user in the completion summary;
  a different key only changes allocation quantities, not items or totals.
- [Garderoben/Büroarbeitsplätze assigned to Grundausbau without explicit
  user classification] → Mitigation: documented here and flagged in the
  completion summary.
- [ZIP bytes change wholesale on rewrite] → Mitigation: verify at the data
  level (re-read and field-by-field diff), not by byte diff.

## Migration Plan

None — the file is shipped example data, re-imported only into empty
databases; existing user databases are untouched.
