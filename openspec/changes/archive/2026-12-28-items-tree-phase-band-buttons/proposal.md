# Proposal: items-tree-phase-band-buttons

## What
Fix the phase group band in the line-item tree:
- The band is painted exactly like the tree's own header row (the style's
  header-section background — the same lighter gray as the column captions),
  not in a darker gray.
- Each phase span gets an MS-Excel-style toggle button right of the phase
  label: a small boxed "[-]" while expanded (click collapses the phase)
  and "[+]" while collapsed (click expands it).
- Collapsing a phase must not leave a gap in the table: the phase's
  subproject columns are removed from the layout entirely (the tree is
  rebuilt) instead of merely hidden, so the remaining columns shift left
  seamlessly and only the phase's "Total" column remains.

## Why
The band still looked darker than the header captions; the collapse toggle
had no clear button affordance; hiding sections at runtime left an empty
strip in the header row.
