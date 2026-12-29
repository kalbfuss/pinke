"""Cost Breakdown Structure (CBS) templates and the built-in SIA BKP seed.

A CBS (German: Kostenstrukturplan) classifies every expense under a code.
Templates are stored in the database; the SIA BKP (Baukostenplan) ships as a
built-in template with its full hierarchy, stored as the exported container
``examples/cbs templates/SIA-BKP.pinke`` and imported on first start. Entries
may reference a parent entry of the same template, forming a tree.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from pinke.i18n import bkp_tr
from pinke.models import LineItem, converted_total, generate_uuid4

DEFAULT_TEMPLATE_NAME = "SIA BKP"
BUILTIN_TEMPLATE_DESCRIPTION = (
    "Cost breakdown structure (BKP) of the Swiss Society of Engineers and Architects"
)
"""Description seeded for the built-in template; shown as stored (like its name)."""
BUILTIN_SIA_BKP_UUID = "437799a5-4f6b-4692-8bac-90b16c5961e5"
"""Permanent cross-installation identity of the built-in SIA BKP template."""
INDENT = "    "  # one indent step per hierarchy depth in entry tables
CBS_ENTRY_TYPES = ("direct", "indirect", "reserves")
"""Stable portable keys for optional CBS entry types, in editor display order."""


@dataclass
class CbsEntry:
    """One position of a CBS template: a code with an optional description.

    ``parent_id`` references another entry of the same template; ``None``
    marks a top-level entry. ``position`` is the explicit order among the
    siblings (entries with the same parent); ``None`` falls back to code order.
    ``entry_type`` is an optional stable key from ``CBS_ENTRY_TYPES``; ``None``
    means that the user has not assigned a cost type.
    """

    code: str
    description: str = ""
    parent_id: int | None = None
    position: int | None = None
    id: int | None = None
    template_id: int | None = None
    entry_type: str | None = None


@dataclass
class CbsTemplate:
    """A Cost Breakdown Structure template with its entries and identity."""

    name: str
    entries: list[CbsEntry] = field(default_factory=list)
    is_builtin: bool = False
    id: int | None = None
    uuid: str | None = None
    """Permanent identity: fixed for the built-in template, random for users."""
    created_at: datetime | None = None
    """UTC creation time; set once at creation and never changed."""
    last_modified: datetime | None = None
    """UTC time of the last change to the template or its entries."""
    description: str = ""
    folder_id: int | None = None
    """The template folder containing this template (None = top level)."""
    position: int | None = None
    """Manual order within the folder's template group."""

    def __post_init__(self) -> None:
        """Assign the fixed built-in UUID or a random user-template UUID."""
        if not self.uuid:
            self.uuid = (
                BUILTIN_SIA_BKP_UUID if self.is_builtin else generate_uuid4()
            )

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


def leaf_entry_codes(entries: list[CbsEntry]) -> set[str]:
    """The codes of lowest-level entries: entries without children."""
    parent_keys = {
        entry.parent_id for entry in entries if entry.parent_id is not None
    }
    return {
        entry.code for entry in entries if _key(entry) not in parent_keys
    }


@dataclass
class CostNode:
    """One visible node of the line-item cost hierarchy (a CBS entry).

    Pure presentation model built by ``cost_tree``; the UI renders it.
    """

    entry: CbsEntry | None
    """The CBS entry; None for a synthetic node of a code missing from the template."""
    code: str
    """The entry's code, or the raw code for a synthetic node."""
    total: float
    """Aggregated line Total of the entry's whole subtree."""
    items: list[tuple[LineItem, str]]
    """Direct line items as (item, display code) pairs in storage order."""
    legacy: bool
    """True when the direct items use a code that is not a lowest-level entry."""
    children: list["CostNode"]
    """Visible child entries, in tree order."""


def cost_tree(entries: list[CbsEntry], items: list[LineItem]) -> list[CostNode]:
    """Build the visible cost hierarchy of a project's line items.

    The tree contains every entry whose subtree holds at least one line
    item plus all of its ancestors, nested per the template hierarchy in
    tree order. Each node aggregates the line totals of its whole
    subtree; direct line items carry display codes numbered
    consecutively ``<code>.01``, ``<code>.02``, ... (starting at 1, shown
    with two digits), also when the entry has only one item. Line items whose code matches no entry are
    attached to synthetic top-level nodes. Nodes of entries with
    children are flagged ``legacy``: their direct items predate the
    lowest-level code rule.
    """
    ordered = sort_entries_tree(entries)
    by_code = {entry.code: entry for entry in entries}
    children: dict[int, list[CbsEntry]] = {}
    for entry in entries:
        if entry.parent_id is not None:
            children.setdefault(entry.parent_id, []).append(entry)

    items_by_code: dict[str, list[LineItem]] = {}
    for item in items:
        items_by_code.setdefault(item.cbs_code, []).append(item)
    for group in items_by_code.values():
        group.sort(key=lambda item: item.id or 0)

    # Subtree totals and item counts, accumulated child before parent
    # (the depth-first order lists every child before its parent).
    totals: dict[int, float] = {}
    counts: dict[int, int] = {}
    for entry in reversed(ordered):
        key = _key(entry)
        own = items_by_code.get(entry.code, [])
        total = sum(converted_total(item) for item in own)
        count = len(own)
        for child in children.get(key, []):
            total += totals[_key(child)]
            count += counts[_key(child)]
        totals[key] = total
        counts[key] = count

    def make_node(entry: CbsEntry | None, code: str) -> CostNode:
        own = items_by_code.get(code, [])
        display = [
            (item, f"{code}.{index:02d}")  # consecutive from 1, two digits
            for index, item in enumerate(own, start=1)
        ]
        key = _key(entry) if entry is not None else -1
        return CostNode(
            entry=entry,
            code=code,
            total=totals.get(key, 0.0) if entry is not None else sum(
                converted_total(item) for item in own
            ),
            items=display,
            legacy=bool(own) and (entry is None or bool(children.get(key))),
            children=[],
        )

    nodes: dict[int, CostNode] = {}
    top_level: list[CostNode] = []
    for entry in ordered:
        key = _key(entry)
        if counts.get(key, 0) == 0:
            continue  # no costs in this subtree: not shown
        node = make_node(entry, entry.code)
        nodes[key] = node
        parent = nodes.get(entry.parent_id) if entry.parent_id is not None else None
        if parent is not None:
            parent.children.append(node)
        else:
            top_level.append(node)
    known_codes = set(by_code)
    for code in sorted(set(items_by_code) - known_codes):
        top_level.append(make_node(None, code))
    return top_level
