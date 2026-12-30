# Tasks

- [x] 1. `src/pinke/ui_helpers.py`: add `make_table_copy_icon(size)` —
  3x3 table grid with a two-pages copy badge at the bottom right,
  drawn like the existing icons (palette pen, white fills, opaque
  badge backing).
- [x] 2. `src/pinke/ui_helpers.py`: redraw `make_refresh_icon(size)` —
  slim 300-degree arc with a filled tangential arrowhead at the
  upper-right arc end, pointing clockwise (approved variant B).
- [x] 3. `src/pinke/app.py`: use `make_table_copy_icon()` for the
  cost-summary Copy action; all other Copy actions keep
  `make_pages_icon()`.
- [x] 4. Verify both implemented icons render byte-identical to the
  user-approved mockups at 32/64/128 px.
- [x] 5. Run targeted tests, then the full suite once.
- [x] 6. Merge the delta into the main spec by hand, archive the
  change, and commit (excluding the untracked `icon-proposals/`
  mockups) in one commit referencing the change name.
