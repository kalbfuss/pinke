"""Cost Breakdown Structure (CBS) templates and the built-in SIA BKP seed.

A CBS (German: Kostenstrukturplan) classifies every expense under a code.
Templates are stored in the database; the SIA BKP (Baukostenplan) ships as a
built-in seed with its full hierarchy (see ``bkp_seed.py``). Entries may
reference a parent entry of the same template, forming a tree.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from pinke.i18n import bkp_tr

DEFAULT_TEMPLATE_NAME = "SIA BKP"
INDENT = "    "  # one indent step per hierarchy depth in entry tables


@dataclass
class CbsEntry:
    """One position of a CBS template: a code with an optional description.

    ``parent_id`` references another entry of the same template; ``None``
    marks a top-level entry. ``position`` is the explicit order among the
    siblings (entries with the same parent); ``None`` falls back to code order.
    """

    code: str
    description: str = ""
    parent_id: int | None = None
    position: int | None = None
    id: int | None = None
    template_id: int | None = None


@dataclass
class CbsTemplate:
    """A Cost Breakdown Structure template with its entries."""

    name: str
    entries: list[CbsEntry] = field(default_factory=list)
    is_builtin: bool = False
    id: int | None = None

    def codes(self) -> list[str]:
        """All entry codes of this template."""
        return [entry.code for entry in self.entries]

    def entry_by_id(self, entry_id: int) -> CbsEntry | None:
        """The entry with the given id, if it belongs to this template."""
        for entry in self.entries:
            if entry.id == entry_id:
                return entry
        return None


def entry_label(entry: CbsEntry) -> str:
    """Display text of a CBS entry: code plus description when present."""
    return f"{entry.code} — {entry.description}" if entry.description else entry.code


def localized_entry_title(template: CbsTemplate, entry: CbsEntry) -> str:
    """Entry title in the active language.

    Built-in seed entries carry the official German wording in the database;
    their title is looked up in the ``pinke-bkp`` gettext domain, whose
    msgids are the German titles (German therefore needs no catalog — the
    lookup returns the msgid). User templates are never translated; a
    user-added entry of the built-in template is only translated when its
    description matches a seed title exactly.
    """
    if template.is_builtin:
        return bkp_tr(entry.description)
    return entry.description


def localized_entry_label(template: CbsTemplate, entry: CbsEntry) -> str:
    """Display text of an entry in the active language: code plus title."""
    title = localized_entry_title(template, entry)
    return f"{entry.code} — {title}" if title else entry.code


def _key(entry: CbsEntry) -> int:
    """Stable lookup key of an entry: its database id, or object id."""
    return entry.id if entry.id is not None else id(entry)


def sort_entries_tree(entries: list[CbsEntry]) -> list[CbsEntry]:
    """Order entries depth-first: each parent directly before its children.

    Siblings are ordered by explicit position when set, otherwise by code, then
    id (unpositioned entries sort after positioned ones). Entries whose
    parent is missing from the list are treated as top-level; cycles
    (prevented by validation) are broken defensively.
    """
    known = {_key(entry) for entry in entries}
    children: dict[int, list[CbsEntry]] = {}
    roots: list[CbsEntry] = []
    for entry in entries:
        if entry.parent_id is not None and entry.parent_id in known:
            children.setdefault(entry.parent_id, []).append(entry)
        else:
            roots.append(entry)

    def sibling_key(entry: CbsEntry) -> tuple:
        position = entry.position if entry.position is not None else float("inf")
        return (position, entry.code, entry.id or 0)
    roots.sort(key=sibling_key)
    for group in children.values():
        group.sort(key=sibling_key)
    ordered: list[CbsEntry] = []
    visited: set[int] = set()

    def visit(entry: CbsEntry) -> None:
        key = _key(entry)
        if key in visited:
            return
        visited.add(key)
        ordered.append(entry)
        for child in children.get(key, []):
            visit(child)

    for entry in roots:
        visit(entry)
    for entry in entries:
        visit(entry)
    return ordered


def entry_depths(entries: list[CbsEntry]) -> dict[int, int]:
    """Map each entry's id to its depth in the tree (top-level entries: 0)."""
    by_key = {_key(entry): entry for entry in entries}
    depths: dict[int, int] = {}

    def depth_of(entry: CbsEntry, visiting: set[int]) -> int:
        key = _key(entry)
        if key in depths:
            return depths[key]
        if key in visiting:
            return 0
        parent = by_key.get(entry.parent_id) if entry.parent_id is not None else None
        visiting.add(key)
        depth = 0 if parent is None else depth_of(parent, visiting) + 1
        visiting.discard(key)
        depths[key] = depth
        return depth

    for entry in entries:
        depth_of(entry, set())
    return depths
