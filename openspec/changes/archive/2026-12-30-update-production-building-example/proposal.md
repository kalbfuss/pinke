# Proposal

## Why

The production building example project ("Produktionsgebäude") ships without
phases, subprojects, or allocations, so it cannot demonstrate the phase and
subproject cost breakdown that the office building example shows. The user
asked to divide it into the phases "Planung", "Überbrückung", and
"Ausführung" and the subprojects "Grundausbau", "Synthese", "Aufreinigung",
and "Isolation".

## What Changes

- Add the three phases and four subprojects (in the user's order) to
  `examples/projects/production-building.pinke` and allocate all 22 line
  items across phase/subproject combinations, each allocation naming both a
  phase and a subproject and allocation quantities summing to the item
  quantity:
  - Area items are assigned directly (Syntheseanlagen and Tanklager →
    Synthese; HPLC-Analytik and Aufreinigung → Aufreinigung; Lagerflächen,
    Garderobeneinrichtungen, Büroarbeitsplätze → Grundausbau), all in phase
    "Ausführung".
  - Shared trades (earthworks, concrete, steel, windows, insulation,
    electrical, heating, ventilation, cooling, sanitary, plaster, floors)
    are distributed across all four subprojects by an equal 25/25/25/25 key,
    all in phase "Ausführung".
  - The fee items (Architekt, HLK-Ingenieur) are split 60/20/20 across
    "Planung"/"Überbrückung"/"Ausführung", each portion distributed across
    the four subprojects by the same 25/25/25/25 key; reserves go wholly to
    "Ausführung", distributed by the same key.
- Extend the examples-import test with the production building invariants
  (phases, subprojects, complete allocations, planning and bridging phases
  carrying only indirect costs).
- Update the `cbs-template-management` spec: the examples requirement text
  and a new scenario for the production building example.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `cbs-template-management`: the requirement "Import the bundled examples on
  first start" is updated (the production building example now also carries
  phases, subprojects, and allocations) and gains a scenario.

## Impact

- `examples/projects/production-building.pinke` (phases, subprojects, and
  allocations added; items, codes, quantities, and prices unchanged)
- `tests/test_storage_portability.py` (new assertion block)
- `openspec/specs/cbs-template-management/spec.md` (requirement text and one
  new scenario)
- No application code changes; the project total (18'570'000 CHF) is
  unchanged because only the allocation of existing amounts changes.
