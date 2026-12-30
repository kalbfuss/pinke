"""Tests for the Qt-free project cost-summary model."""
import pytest

from pinke.cbs import CbsEntry
from pinke.cost_summary import SummaryColumnKey, SummaryRowKey, build_cost_summary
from pinke.models import LineItem, LineItemAllocation, Phase, Subproject


def test_direct_entry_type_and_top_level_anchor_determine_row():
    root = CbsEntry(code="1", id=1, entry_type="indirect")
    child = CbsEntry(code="11", id=2, parent_id=1, entry_type="reserves")
    leaf = CbsEntry(code="111", id=3, parent_id=2, entry_type="direct")
    item = LineItem(
        project_id=1,
        description="work",
        quantity=2,
        unit_price=50,
        cbs_code="111",
        id=10,
        currency_code="EUR",
    )
    allocations = {
        10: [LineItemAllocation(line_item_id=10, quantity=2, phase_id=100, subproject_id=200)]
    }

    model = build_cost_summary(
        [leaf, root, child],
        [item],
        allocations,
        lambda currency, amount: amount * 1.1 if currency == "EUR" else amount,
    )

    row = SummaryRowKey(entry_type="direct", top_level_code="1")
    column = SummaryColumnKey(phase_id=100, subproject_id=200)
    assert model.rows == [row]
    assert model.facts[(row, column)] == pytest.approx(110)
    assert [entry.code for entry in model.entries] == ["1", "11", "111"]


def test_missing_direct_type_is_not_inherited_from_parent():
    root = CbsEntry(code="1", id=1, entry_type="direct")
    leaf = CbsEntry(code="11", id=2, parent_id=1, entry_type=None)
    item = LineItem(project_id=1, description="work", quantity=1, unit_price=20, cbs_code="11", id=10)

    model = build_cost_summary([root, leaf], [item], {}, lambda _currency, amount: amount)

    assert model.rows == [SummaryRowKey(entry_type=None, top_level_code="1")]


def test_same_ancestor_can_appear_under_multiple_ordered_types():
    root = CbsEntry(code="1", id=1, entry_type="indirect")
    direct = CbsEntry(code="11", id=2, parent_id=1, entry_type="direct")
    indirect = CbsEntry(code="12", id=3, parent_id=1, entry_type="indirect")
    reserves = CbsEntry(code="13", id=4, parent_id=1, entry_type="reserves")
    unassigned = CbsEntry(code="14", id=5, parent_id=1, entry_type=None)
    items = [
        LineItem(project_id=1, description=code, quantity=1, unit_price=10, cbs_code=code, id=index)
        for index, code in enumerate(("14", "13", "12", "11"), start=10)
    ]

    model = build_cost_summary(
        [unassigned, reserves, indirect, direct, root],
        items,
        {},
        lambda _currency, amount: amount,
    )

    assert model.rows == [
        SummaryRowKey(entry_type="direct", top_level_code="1"),
        SummaryRowKey(entry_type="indirect", top_level_code="1"),
        SummaryRowKey(entry_type="reserves", top_level_code="1"),
        SummaryRowKey(entry_type=None, top_level_code="1"),
    ]


def test_unknown_code_uses_synthetic_row_and_keeps_amount():
    item = LineItem(project_id=1, description="legacy", quantity=2, unit_price=15, cbs_code="missing", id=10)

    model = build_cost_summary([], [item], {}, lambda _currency, amount: amount)

    row = SummaryRowKey(entry_type=None, top_level_code=None)
    column = SummaryColumnKey(phase_id=None, subproject_id=None)
    assert model.rows == [row]
    assert model.facts[(row, column)] == 30


def test_legacy_item_without_allocations_uses_whole_quantity():
    item = LineItem(project_id=1, description="legacy", quantity=2, unit_price=50, cbs_code="11", id=10)
    entry = CbsEntry(code="11", id=2, entry_type="direct")

    model = build_cost_summary([entry], [item], {}, lambda _currency, amount: amount)

    row = SummaryRowKey(entry_type="direct", top_level_code="11")
    column = SummaryColumnKey(phase_id=None, subproject_id=None)
    assert model.facts[(row, column)] == 100


def test_direct_costs_and_credits_are_converted_independently():
    entry = CbsEntry(code="11", id=2, entry_type="direct")
    item = LineItem(
        project_id=1,
        description="direct",
        quantity=50,
        unit_price=999,
        cbs_code="11",
        id=10,
        use_unit=False,
        currency_code="EUR",
    )
    allocations = {
        10: [
            LineItemAllocation(line_item_id=10, quantity=100, phase_id=1, subproject_id=1),
            LineItemAllocation(line_item_id=10, quantity=-50, phase_id=2, subproject_id=2),
        ]
    }

    def convert(currency, amount):
        assert currency == "EUR"
        return amount * (1.1 if amount >= 0 else 1.05)

    model = build_cost_summary([entry], [item], allocations, convert)

    row = SummaryRowKey(entry_type="direct", top_level_code="11")
    assert model.facts[(row, SummaryColumnKey(1, 1))] == pytest.approx(110)
    assert model.facts[(row, SummaryColumnKey(2, 2))] == pytest.approx(-52.5)
    assert sum(model.facts.values()) == pytest.approx(57.5)


def test_configured_phase_subproject_matrix_keeps_all_combinations():
    """Every configured phase/subproject pair gets a detail column."""
    phases = [
        Phase(project_id=1, name="Planning", id=1),
        Phase(project_id=1, name="Execution", id=2),
    ]
    subprojects = [
        Subproject(project_id=1, name="A", id=1),
        Subproject(project_id=1, name="B", id=2),
    ]

    model = build_cost_summary(
        [], [], {}, lambda _currency, amount: amount,
        phases=phases, subprojects=subprojects,
    )

    assert model.columns == [
        SummaryColumnKey(1, 1),
        SummaryColumnKey(1, 2),
        SummaryColumnKey(2, 1),
        SummaryColumnKey(2, 2),
    ]


def test_partial_unassigned_allocations_add_synthetic_dimensions_once():
    """Partial allocations appear in synthetic groups without duplication."""
    entry = CbsEntry(code="11", id=2, entry_type="direct")
    item = LineItem(project_id=1, description="work", quantity=3, unit_price=10, cbs_code="11", id=10)
    allocations = {
        10: [
            LineItemAllocation(line_item_id=10, quantity=1, phase_id=1, subproject_id=None),
            LineItemAllocation(line_item_id=10, quantity=2, phase_id=None, subproject_id=1),
        ]
    }

    model = build_cost_summary(
        [entry], [item], allocations, lambda _currency, amount: amount,
        phases=[Phase(project_id=1, name="Planning", id=1)],
        subprojects=[Subproject(project_id=1, name="A", id=1)],
    )

    assert model.phase_ids == (1, None)
    assert model.subproject_ids == (1, None)
    assert len(model.columns) == 4
    projection = model.project()
    row = SummaryRowKey(entry_type="direct", top_level_code="11")
    assert projection.value(row, SummaryColumnKey(1, None)) == 10
    assert projection.value(row, SummaryColumnKey(None, 1)) == 20
    assert projection.total() == 30


def test_empty_dimensions_keep_visible_members_or_grand_total_only():
    """Synthetic members keep a non-empty dimension visible when possible."""
    phase = Phase(project_id=1, name="Planning", id=1)
    subproject = Subproject(project_id=1, name="A", id=1)
    convert = lambda _currency, amount: amount

    sub_only = build_cost_summary([], [], {}, convert, subprojects=[subproject])
    phase_only = build_cost_summary([], [], {}, convert, phases=[phase])
    neither = build_cost_summary([], [], {}, convert)

    assert sub_only.columns == [SummaryColumnKey(None, 1)]
    assert phase_only.columns == [SummaryColumnKey(1, None)]
    assert neither.columns == []


def test_switches_aggregate_independently_and_together_without_losing_totals():
    """Hiding either first level combines the remaining second-level keys."""
    root = CbsEntry(code="1", id=1)
    direct = CbsEntry(code="11", id=2, parent_id=1, entry_type="direct")
    indirect = CbsEntry(code="12", id=3, parent_id=1, entry_type="indirect")
    items = [
        LineItem(project_id=1, description="direct", quantity=1, unit_price=10, cbs_code="11", id=10),
        LineItem(project_id=1, description="indirect", quantity=2, unit_price=10, cbs_code="12", id=11),
    ]
    allocations = {
        10: [LineItemAllocation(line_item_id=10, quantity=1, phase_id=1, subproject_id=1)],
        11: [LineItemAllocation(line_item_id=11, quantity=2, phase_id=2, subproject_id=1)],
    }
    model = build_cost_summary(
        [root, direct, indirect], items, allocations,
        lambda _currency, amount: amount,
        phases=[
            Phase(project_id=1, name="Planning", id=1),
            Phase(project_id=1, name="Execution", id=2),
        ],
        subprojects=[Subproject(project_id=1, name="A", id=1)],
    )
    direct_row = SummaryRowKey(entry_type="direct", top_level_code="1")
    indirect_row = SummaryRowKey(entry_type="indirect", top_level_code="1")

    full = model.project()
    hidden_rows = model.project(hide_cost_types=True)
    hidden_columns = model.project(hide_phases=True)
    hidden_both = model.project(hide_cost_types=True, hide_phases=True)

    assert full.total([direct_row]) == 10
    assert full.total([indirect_row]) == 20
    assert full.total(columns=[SummaryColumnKey(2, 1)]) == 20
    assert full.total(columns=[column for column in full.columns if column.phase_id == 1]) == 10

    combined_row = SummaryRowKey(entry_type=None, top_level_code="1")
    assert hidden_rows.rows == [combined_row]
    assert hidden_rows.value(combined_row, SummaryColumnKey(1, 1)) == 10
    assert hidden_rows.value(combined_row, SummaryColumnKey(2, 1)) == 20

    combined_column = SummaryColumnKey(phase_id=None, subproject_id=1)
    assert hidden_columns.columns == [combined_column]
    assert hidden_columns.value(direct_row, combined_column) == 10
    assert hidden_columns.value(indirect_row, combined_column) == 20

    assert hidden_both.rows == [combined_row]
    assert hidden_both.columns == [combined_column]
    assert hidden_both.value(combined_row, combined_column) == 30
    assert full.total() == hidden_rows.total() == hidden_columns.total() == hidden_both.total() == 30
    assert model.project().rows == [direct_row, indirect_row]


def test_zero_net_fact_keeps_its_row_and_reconciles_to_zero():
    """A zero-net detail fact remains present instead of disappearing."""
    entry = CbsEntry(code="11", id=2, entry_type="direct")
    items = [
        LineItem(project_id=1, description="cost", quantity=100, unit_price=0, cbs_code="11", id=10, use_unit=False),
        LineItem(project_id=1, description="credit", quantity=-100, unit_price=0, cbs_code="11", id=11, use_unit=False),
    ]
    allocations = {
        10: [LineItemAllocation(line_item_id=10, quantity=100, phase_id=1, subproject_id=1)],
        11: [LineItemAllocation(line_item_id=11, quantity=-100, phase_id=1, subproject_id=1)],
    }

    model = build_cost_summary(
        [entry], items, allocations, lambda _currency, amount: amount,
        phases=[Phase(project_id=1, name="Planning", id=1)],
        subprojects=[Subproject(project_id=1, name="A", id=1)],
    )

    row = SummaryRowKey(entry_type="direct", top_level_code="11")
    column = SummaryColumnKey(1, 1)
    projection = model.project()
    assert model.rows == [row]
    assert (row, column) in projection.values
    assert projection.value(row, column) == 0
    assert projection.total([row]) == 0
    assert projection.total() == 0


def _phase_amount_model(amounts: dict[int, float]):
    """A model whose single row holds one fact per phase with the given amount."""
    root = CbsEntry(code="1", id=1, entry_type="direct")
    leaf = CbsEntry(code="11", id=2, parent_id=1, entry_type="direct")
    phases = [Phase(project_id=1, name=f"P{phase_id}", id=phase_id) for phase_id in amounts]
    items = []
    allocations = {}
    for index, (phase_id, amount) in enumerate(amounts.items(), start=10):
        items.append(
            LineItem(
                project_id=1,
                description=f"item {index}",
                quantity=1,
                unit_price=amount,
                cbs_code="11",
                id=index,
            )
        )
        allocations[index] = [
            LineItemAllocation(line_item_id=index, quantity=1, phase_id=phase_id)
        ]
    return build_cost_summary(
        [root, leaf], items, allocations, lambda _currency, amount: amount, phases=phases
    )


def test_rounding_rounds_cells_to_nearest_multiple_halves_away_from_zero():
    model = _phase_amount_model({100: 2300, 200: 2600, 300: 2500, 400: -2500, 500: 2400})
    row = SummaryRowKey(entry_type="direct", top_level_code="1")

    projection = model.project(rounding=5000)

    values = {
        column.phase_id: projection.value(row, column)
        for column in projection.columns
    }
    assert values == {100: 0, 200: 5000, 300: 5000, 400: -5000, 500: 0}


def test_rounding_totals_sum_the_rounded_cells():
    row = SummaryRowKey(entry_type="direct", top_level_code="1")

    projection = _phase_amount_model({100: 2400, 200: 2400}).project(rounding=5000)
    assert projection.total([row]) == 0  # 0 + 0, not round(4800) == 5000

    projection = _phase_amount_model({100: 2600, 200: 2600}).project(rounding=5000)
    assert projection.total([row]) == 10000  # 5000 + 5000, not round(5200) == 5000


def test_rounding_hidden_levels_sum_the_rounded_base_facts():
    model = _phase_amount_model({100: 2600, 200: 2600})
    row = SummaryRowKey(entry_type="direct", top_level_code="1")
    column = SummaryColumnKey(phase_id=None, subproject_id=None)

    projection = model.project(hide_phases=True, rounding=5000)

    # the two phase facts combine into one cell: 5000 + 5000, not round(5200)
    assert projection.value(row, column) == 10000
    assert projection.total() == 10000


def test_rounding_ignores_float_noise_at_half_multiples():
    """Noise just below a half multiple still rounds away from zero."""
    model = _phase_amount_model(
        {100: 7499.9999999925, 200: 2499.9999999975003, 300: -7499.9999999925}
    )
    row = SummaryRowKey(entry_type="direct", top_level_code="1")

    projection = model.project(rounding=5000)

    values = {
        column.phase_id: projection.value(row, column)
        for column in projection.columns
    }
    assert values == {100: 10000, 200: 5000, 300: -10000}

    # a genuine cent value below the boundary still rounds to the nearer multiple
    projection = _phase_amount_model({100: 7499.99}).project(rounding=5000)
    assert projection.total() == 5000


def test_rounding_totals_are_invariant_across_level_switches():
    """Toggling level switches never changes totals while rounding is active."""
    root = CbsEntry(code="1", id=1, entry_type="direct")
    direct = CbsEntry(code="11", id=2, parent_id=1, entry_type="direct")
    indirect = CbsEntry(code="12", id=3, parent_id=1, entry_type="indirect")
    phases = [
        Phase(project_id=1, name=f"P{phase_id}", id=phase_id)
        for phase_id in (100, 200)
    ]
    items = [
        LineItem(
            project_id=1,
            description=description,
            quantity=1,
            unit_price=2600,
            cbs_code=code,
            id=index,
        )
        for index, (description, code) in enumerate(
            (("d100", "11"), ("d200", "11"), ("i100", "12"), ("i200", "12")),
            start=10,
        )
    ]
    allocations = {
        item.id: [
            LineItemAllocation(
                line_item_id=item.id,
                quantity=1,
                phase_id=100 if "100" in item.description else 200,
            )
        ]
        for item in items
    }
    model = build_cost_summary(
        [root, direct, indirect],
        items,
        allocations,
        lambda _currency, amount: amount,
        phases=phases,
    )

    totals = {
        (hide_cost_types, hide_phases): model.project(
            hide_cost_types=hide_cost_types,
            hide_phases=hide_phases,
            rounding=5000,
        ).total()
        for hide_cost_types in (False, True)
        for hide_phases in (False, True)
    }

    # every fact rounds to 5000; all four views report the same grand total
    assert set(totals.values()) == {20000}


def test_project_without_rounding_keeps_exact_values_and_rejects_invalid_amounts():
    model = _phase_amount_model({100: 2300})
    row = SummaryRowKey(entry_type="direct", top_level_code="1")
    column = SummaryColumnKey(phase_id=100, subproject_id=None)

    assert model.project().value(row, column) == 2300
    with pytest.raises(ValueError):
        model.project(rounding=0)
    with pytest.raises(ValueError):
        model.project(rounding=True)
