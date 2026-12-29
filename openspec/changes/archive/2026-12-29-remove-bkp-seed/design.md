# Design

Single source of truth: `examples/cbs templates/SIA-BKP.pinke` (committed) holds
the complete BKP hierarchy with titles, parent keys, positions, and entry
types. `bkp_seed.py` is deleted; no `tr()` calls lived there, so the gettext
template is unchanged.

`_builtin_additions(row, data)` rework: the local built-in row (installed from
that archive on first start) is authoritative. For each archived entry with a
code that exists locally, description, parent code, and type must match the
local row — a mismatch raises `builtin_conflict` (field "userEntry"). Archived
codes without a local row are returned as user additions (applied by
`_apply_builtin_template` as before). Local codes missing from the archive
are kept silently: the local row wins, which makes re-importing an older
builtin archive a safe no-op instead of a conflict. The identity checks
(fixed UUID, built-in flag, name) are unchanged. The asymmetric type rule is
kept: an archive entry without a type never conflicts with a typed local row,
so older type-less archives still import as no-ops.

Tests read the example container with `read_container` +
`default_examples_dir()` and assert the same invariants the seed list
previously guaranteed (917 unique codes, non-empty titles, roots
0/1/2/3/4/5/9, parents listed before children, the 2→21→211→211.0 chain,
type totals direct 625 / indirect 286 / reserves 6 with group 58 as reserves,
representative chapter/group types, and that every title is covered by the
hand-maintained `pinke-bkp` catalog).

qt-ui-design skill: no UI change. Non-applicable sections: all interactive
guidelines.
