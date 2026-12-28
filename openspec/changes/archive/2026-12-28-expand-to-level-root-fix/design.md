# Design

## Context

`expand_to_level(level)` walks the tree and sets `expanded = item_level <
level` only for rows whose key is an entry; the project root row
(`("project", id)`) is skipped, so a manually collapsed root stays collapsed
and hides every deeper row — the toolbar action appears broken.

## Decision

In the `apply` walk, expand the project root unconditionally
(`item.setExpanded(True)` for `key[0] == "project"`). The root is the tree's
anchor: it is always expanded after a refresh already, and level 1 shows only
the root row regardless of its own expansion state (its children are
collapsed at level 1), so always expanding it changes nothing visually at
level 1 while making every deeper level reachable. Entry-node handling is
unchanged.

## qt-ui-design skill notes

Bug fix, no design change: the level menu already lists the levels; this only
restores reachability of the rows below the root. No visual-only tests — the
regression test asserts visible row keys (behavior).
