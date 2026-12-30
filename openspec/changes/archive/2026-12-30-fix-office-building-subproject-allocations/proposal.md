# Proposal

## Why

The office building example assigns its project-level indirect costs
(fees, site setup, construction-period ancillary costs, reserves) to a
phase only, with no subproject. In the subproject cost breakdown these
amounts appear unassigned, so the example contradicts its own purpose of
demonstrating a complete phase/subproject cost distribution.

## What Changes

- Every allocation row of the office building example names both a phase
  and a subproject.
- Project-level indirect costs and reserves are distributed across the
  four subprojects by an allocation key derived from the subprojects'
  direct-cost shares (Grundausbau 56%, Büros 17%, Kantine 14%,
  Auditorium 13%).
- The architect fee keeps its Planung/Ausführung split; each phase portion
  is distributed across the subprojects with the same key.
- The acoustic planning fee (297.4), which exists for the auditorium,
  is assigned wholly to the "Auditorium" subproject.
- The examples-import test asserts that every allocation of the office
  building example names both a phase and a subproject.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `cbs-template-management`: the "Office building example shows phases
  and subprojects" scenario of the first-start import requirement is
  tightened to state that each allocation names both a phase and a
  subproject.

## Impact

- `examples/projects/office-building.pinke` (allocation rows of items
  14-25 rewritten; quantities, prices, and codes unchanged).
- `tests/test_storage_portability.py` (additional assertions).
- `openspec/specs/cbs-template-management/spec.md` (one scenario).
- No application code changes.
