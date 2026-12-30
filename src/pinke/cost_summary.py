"""Qt-free pivot calculations for project cost summaries."""
from __future__ import annotations

from collections.abc import Callable, Container, Sequence
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from pinke.cbs import CbsEntry, sort_entries_tree
from pinke.models import (
    LineItem,
    LineItemAllocation,
    Phase,
    Subproject,
    allocation_local_amount,
    item_allocations,
)


@dataclass(frozen=True)
class SummaryRowKey:
    """Identity of a pivot row before or after cost-type projection.

    ``entry_type`` is the directly assigned CBS entry's optional type. A
    ``top_level_code`` of None identifies the synthetic Unknown row; known
    rows always carry their top-level ancestor's code.
    """

    entry_type: str | None
    top_level_code: str | None


@dataclass(frozen=True)
class SummaryColumnKey:
    """Identity of a phase/subproject detail column.

    None IDs represent synthetic unassigned members or, during projection,
    the hidden phase level.
    """

    phase_id: int | None
    subproject_id: int | None


def _round_to_multiple(value: float, step: int) -> float:
    """Round ``value`` to the nearest multiple of ``step``, halves away from zero.

    Commercial rounding: 2500 rounds to 5000 and -2500 to -5000 for a step
    of 5000. The value is first snapped to six decimal places so binary
    float noise from quantity/price products and currency conversion
    cannot push an exact half multiple across the rounding boundary. The
    result is always an exact multiple of ``step``.
    """
    snapped = Decimal(repr(value)).quantize(Decimal("0.000001"))
    quotient = abs(snapped) / Decimal(step)
    rounded = int(quotient.quantize(Decimal("1"), rounding=ROUND_HALF_UP)) * step
    return float(rounded if snapped >= 0 else -rounded)


@dataclass
class PivotProjection:
    """One visible pivot projection aggregated from immutable base facts."""

    rows: list[SummaryRowKey]
    columns: list[SummaryColumnKey]
    values: dict[tuple[SummaryRowKey, SummaryColumnKey], float]
    hide_cost_types: bool = False
    hide_phases: bool = False

    def value(self, row: SummaryRowKey, column: SummaryColumnKey) -> float:
        """Return a detail value, using zero for an empty matrix cell."""
        return self.values.get((row, column), 0.0)

    def total(
        self,
        rows: Container[SummaryRowKey] | None = None,
        columns: Container[SummaryColumnKey] | None = None,
    ) -> float:
        """Sum projected facts matching optional row and column containers.

        Totals always come from projected base facts rather than other
        subtotals, so group and grand totals cannot be counted twice.
        """
        return sum(
            (
                amount
                for (row, column), amount in self.values.items()
                if (rows is None or row in rows)
                and (columns is None or column in columns)
            ),
            0.0,
        )


@dataclass
class CostSummaryModel:
    """Aggregated facts and dimensions used to create pivot projections."""

    entries: tuple[CbsEntry, ...]
    facts: dict[tuple[SummaryRowKey, SummaryColumnKey], float]
    rows: list[SummaryRowKey]
    phases: tuple[Phase, ...]
    subprojects: tuple[Subproject, ...]
    phase_ids: tuple[int | None, ...]
    subproject_ids: tuple[int | None, ...]
    columns: list[SummaryColumnKey]

    def project(
        self,
        hide_cost_types: bool = False,
        hide_phases: bool = False,
        rounding: int | None = None,
    ) -> PivotProjection:
        """Project base facts with either first level hidden independently.

        Hidden cost types combine rows with the same top-level CBS code.
        Hidden phases combine columns with the same subproject ID. Synthetic
        unassigned members participate in the same aggregation rules.
        ``rounding`` optionally rounds every base fact to the nearest
        multiple of that amount (halves away from zero) BEFORE level
        aggregation; aggregated cells, groups, and totals sum the rounded
        facts, so every reported amount stays a multiple of the rounding
        amount and every total is invariant across level switches.
        """
        if rounding is not None and (
            isinstance(rounding, bool) or not isinstance(rounding, int) or rounding < 1
        ):
            raise ValueError(f"Invalid rounding amount: {rounding!r}")
        row_map = {
            row: (
                SummaryRowKey(entry_type=None, top_level_code=row.top_level_code)
                if hide_cost_types
                else row
            )
            for row in self.rows
        }
        column_map = {
            column: (
                SummaryColumnKey(
                    phase_id=None, subproject_id=column.subproject_id
                )
                if hide_phases
                else column
            )
            for column in self.columns
        }

        if hide_cost_types:
            entry_order = {
                entry.code: index for index, entry in enumerate(self.entries)
            }
            rows = sorted(
                set(row_map.values()),
                key=lambda row: (
                    entry_order.get(row.top_level_code, len(entry_order)),
                    row.top_level_code is None,
                    row.top_level_code or "",
                ),
            )
        else:
            rows = list(self.rows)

        if hide_phases:
            subproject_order = {
                subproject_id: index
                for index, subproject_id in enumerate(self.subproject_ids)
            }
            columns = sorted(
                set(column_map.values()),
                key=lambda column: subproject_order[column.subproject_id],
            )
        else:
            columns = list(self.columns)

        values: dict[tuple[SummaryRowKey, SummaryColumnKey], float] = {}
        for (row, column), amount in self.facts.items():
            key = (row_map[row], column_map[column])
            if rounding is not None:
                amount = _round_to_multiple(amount, rounding)
            values[key] = values.get(key, 0.0) + amount
        return PivotProjection(
            rows=rows,
            columns=columns,
            values=values,
            hide_cost_types=hide_cost_types,
            hide_phases=hide_phases,
        )


def _entry_key(entry: CbsEntry) -> int:
    """Return the stable lookup key for a persisted or pure-model entry."""
    return entry.id if entry.id is not None else id(entry)


def build_cost_summary(
    entries: list[CbsEntry],
    items: list[LineItem],
    allocations: dict[int, list[LineItemAllocation]],
    convert_amount: Callable[[str | None, float], float],
    *,
    phases: Sequence[Phase] = (),
    subprojects: Sequence[Subproject] = (),
) -> CostSummaryModel:
    """Build converted facts and dimensions for project cost pivots.

    The converter receives the item's currency code and each local allocation
    amount independently. Missing allocation rows use the shared legacy
    fallback. Row types come only from the directly assigned entry, never from
    its ancestors; unknown codes receive a synthetic row under no type.
    Configured dimensions retain their input order and synthetic unassigned
    members are appended only when needed.
    """
    ordered = sort_entries_tree(entries)
    by_code = {entry.code: entry for entry in ordered}
    by_key = {_entry_key(entry): entry for entry in ordered}
    top_levels: dict[int, CbsEntry] = {}

    def top_level(entry: CbsEntry) -> CbsEntry:
        """Find and memoize an entry's top-level ancestor defensively."""
        key = _entry_key(entry)
        if key in top_levels:
            return top_levels[key]
        path: list[CbsEntry] = []
        visited: set[int] = set()
        current = entry
        while True:
            current_key = _entry_key(current)
            if current_key in top_levels:
                root = top_levels[current_key]
                break
            if current_key in visited:
                root = current
                break
            visited.add(current_key)
            path.append(current)
            parent = (
                by_key.get(current.parent_id)
                if current.parent_id is not None
                else None
            )
            if parent is None:
                root = current
                break
            current = parent
        for path_entry in path:
            top_levels[_entry_key(path_entry)] = root
        return root

    def row_for(item: LineItem) -> SummaryRowKey:
        """Return the item's direct-type and top-level-ancestor row key."""
        entry = by_code.get(item.cbs_code)
        if entry is None:
            return SummaryRowKey(entry_type=None, top_level_code=None)
        return SummaryRowKey(
            entry_type=entry.entry_type,
            top_level_code=top_level(entry).code,
        )

    facts: dict[tuple[SummaryRowKey, SummaryColumnKey], float] = {}
    for item in items:
        row = row_for(item)
        for allocation in item_allocations(item, allocations.get(item.id)):
            column = SummaryColumnKey(
                phase_id=allocation.phase_id,
                subproject_id=allocation.subproject_id,
            )
            key = (row, column)
            local_amount = allocation_local_amount(item, allocation)
            amount = convert_amount(item.currency_code, local_amount)
            facts[key] = facts.get(key, 0.0) + amount

    type_order = {
        value: index
        for index, value in enumerate(("direct", "indirect", "reserves", None))
    }
    entry_order = {entry.code: index for index, entry in enumerate(ordered)}

    def row_order(row: SummaryRowKey) -> tuple:
        """Sort cost types in display order, then CBS rows in tree order."""
        return (
            type_order[row.entry_type],
            entry_order.get(row.top_level_code, len(entry_order)),
            row.top_level_code is None,
            row.top_level_code or "",
        )

    rows = sorted({row for row, _column in facts}, key=row_order)
    phase_ids = [phase.id for phase in phases]
    subproject_ids = [subproject.id for subproject in subprojects]
    fact_columns = [column for _row, column in facts]
    if (
        any(column.phase_id is None for column in fact_columns)
        or (not phase_ids and (subproject_ids or facts))
    ) and None not in phase_ids:
        phase_ids.append(None)
    if (
        any(column.subproject_id is None for column in fact_columns)
        or (not subproject_ids and (phase_ids or facts))
    ) and None not in subproject_ids:
        subproject_ids.append(None)
    columns = [
        SummaryColumnKey(phase_id=phase_id, subproject_id=subproject_id)
        for phase_id in phase_ids
        for subproject_id in subproject_ids
    ]
    return CostSummaryModel(
        entries=tuple(ordered),
        facts=facts,
        rows=rows,
        phases=tuple(phases),
        subprojects=tuple(subprojects),
        phase_ids=tuple(phase_ids),
        subproject_ids=tuple(subproject_ids),
        columns=columns,
    )
