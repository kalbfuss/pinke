"""Tests for the CBS model dataclasses, tree helpers, and the BKP example archive."""
from collections import Counter
import uuid

import pytest

from pinke.cbs import (
    BUILTIN_SIA_BKP_UUID,
    DEFAULT_TEMPLATE_NAME,
    CbsEntry,
    CbsTemplate,
    entry_depths,
    sort_entries_tree,
)


def _bkp_example_entries():
    """The canonical BKP data: (code, title, parent_code, entry_type) from the
    bundled example archive ``examples/cbs templates/SIA-BKP.pinke``."""
    from pinke.portability import read_container
    from pinke.storage_portability import (
        TEMPLATE_EXAMPLES_SUBDIR,
        default_examples_dir,
    )

    package = read_container(
        default_examples_dir() / TEMPLATE_EXAMPLES_SUBDIR / "SIA-BKP.pinke"
    )
    entries = package.template.entries
    by_key = {entry.key: entry for entry in entries}
    return [
        (
            entry.code,
            entry.description,
            by_key[entry.parent_key].code if entry.parent_key is not None else None,
            entry.entry_type,
        )
        for entry in entries
    ]


def test_bkp_example_archive_is_the_full_edict_hierarchy():
    """The bundled BKP example archive is the full edict.ch listing: 917 entries."""
    entries = _bkp_example_entries()
    assert len(entries) == 917
    codes = [code for code, _title, _parent, _type in entries]
    assert len(set(codes)) == len(codes)
    assert all(title for _code, title, _parent, _type in entries)
    assert DEFAULT_TEMPLATE_NAME == "SIA BKP"
    # main chapters 0-5 and 9 are top-level
    roots = [code for code, _title, parent, _type in entries if parent is None]
    assert roots == ["0", "1", "2", "3", "4", "5", "9"]
    # every parent code exists and is listed before its children
    seen = set()
    for code, _title, parent, _type in entries:
        if parent is not None:
            assert parent in seen
        seen.add(code)
    # spot-check a known chain: 2 -> 21 -> 211 -> 211.0
    by_code = {code: (title, parent) for code, title, parent, _type in entries}
    assert by_code["2"] == ("Gebäude", None)
    assert by_code["21"] == ("Rohbau 1", "2")
    assert by_code["211"] == ("Baumeisterarbeiten", "21")
    assert by_code["211.1"] == ("Gerüste", "211")


def test_bkp_example_entry_types_cover_all_entries_with_documented_totals():
    """Every archived entry has exactly one type with the reviewed aggregate counts."""
    types = {code: entry_type for code, _title, _parent, entry_type in _bkp_example_entries()}

    assert len(types) == 917
    assert Counter(types.values()) == Counter(
        {"direct": 625, "indirect": 286, "reserves": 6}
    )
    assert {
        code for code, entry_type in types.items() if entry_type == "reserves"
    } == {"58", "580", "581", "582", "583", "589"}


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("0", "indirect"),
        ("1", "direct"),
        ("2", "direct"),
        ("3", "direct"),
        ("4", "direct"),
        ("5", "indirect"),
        ("9", "direct"),
        ("00", "indirect"),
        ("05", "direct"),
        ("050", "direct"),
        ("06", "direct"),
        ("060", "direct"),
        ("09", "indirect"),
        ("10", "indirect"),
        ("101.1", "indirect"),
        ("11", "direct"),
        ("12", "indirect"),
        ("123.0", "indirect"),
        ("13", "indirect"),
        ("14", "direct"),
        ("17", "direct"),
        ("19", "indirect"),
        ("20", "direct"),
        ("28", "direct"),
        ("29", "indirect"),
        ("30", "direct"),
        ("38", "direct"),
        ("39", "indirect"),
        ("40", "direct"),
        ("48", "direct"),
        ("49", "indirect"),
        ("50", "indirect"),
        ("57", "indirect"),
        ("59", "indirect"),
        ("90", "direct"),
        ("98", "direct"),
        ("99", "indirect"),
        ("991", "indirect"),
        ("211.1", "direct"),
    ],
)
def test_bkp_example_entry_types_representative_chapters_groups_and_descendants(
    code, expected
):
    types = {c: t for c, _title, _parent, t in _bkp_example_entries()}
    assert types[code] == expected


def test_builtin_template_uuid_is_the_fixed_canonical_uuid4():
    parsed = uuid.UUID(BUILTIN_SIA_BKP_UUID)

    assert BUILTIN_SIA_BKP_UUID == "437799a5-4f6b-4692-8bac-90b16c5961e5"
    assert parsed.version == 4
    assert parsed.variant == uuid.RFC_4122
    assert str(parsed) == BUILTIN_SIA_BKP_UUID
    assert CbsTemplate(name="SIA BKP", is_builtin=True).uuid == BUILTIN_SIA_BKP_UUID
    assert CbsTemplate(name="Renamed", is_builtin=True).uuid == BUILTIN_SIA_BKP_UUID


def test_user_template_uuids_are_distinct_uuid4_and_explicit_values_survive():
    first = CbsTemplate(name="First")
    second = CbsTemplate(name="Second")
    explicit = "123e4567-e89b-42d3-a456-426614174000"

    for template in (first, second):
        parsed = uuid.UUID(template.uuid)
        assert parsed.version == 4
        assert parsed.variant == uuid.RFC_4122
        assert str(parsed) == template.uuid
    assert first.uuid != second.uuid
    assert CbsTemplate(name="Explicit", uuid=explicit).uuid == explicit


def test_template_uuid_does_not_shift_existing_positional_fields():
    entries = [CbsEntry(code="2")]

    template = CbsTemplate("Plan", entries, False, 7)

    assert template.name == "Plan"
    assert template.entries is entries
    assert template.is_builtin is False
    assert template.id == 7
    assert uuid.UUID(template.uuid).version == 4


def test_template_codes_entry_by_id_and_defaults():
    template = CbsTemplate(
        name="Plan",
        entries=[
            CbsEntry(code="2", description="Building", id=1),
            CbsEntry(code="21", description="Shell", id=2, parent_id=1),
        ],
    )
    assert template.codes() == ["2", "21"]
    assert template.is_builtin is False
    assert template.id is None
    assert template.entry_by_id(2).code == "21"
    assert template.entry_by_id(99) is None
    assert CbsEntry(code="9").description == ""
    assert CbsEntry(code="9").parent_id is None
    assert CbsEntry(code="9").entry_type is None


def test_entry_type_does_not_shift_existing_positional_fields():
    """The optional type is appended after all pre-existing entry fields."""
    entry = CbsEntry("2", "Building", 1, 3, 7, 8)

    assert entry.code == "2"
    assert entry.description == "Building"
    assert entry.parent_id == 1
    assert entry.position == 3
    assert entry.id == 7
    assert entry.template_id == 8
    assert entry.entry_type is None
    assert CbsEntry(code="2", entry_type="direct").entry_type == "direct"


def test_sort_entries_tree_orders_parents_before_children():
    entries = [
        CbsEntry(code="211", id=3, parent_id=2),
        CbsEntry(code="2", id=1),
        CbsEntry(code="21", id=2, parent_id=1),
        CbsEntry(code="9", id=4),
        CbsEntry(code="211.0", id=5, parent_id=3),
    ]
    ordered = sort_entries_tree(entries)
    assert [e.code for e in ordered] == ["2", "21", "211", "211.0", "9"]


def test_sort_entries_tree_flat_entries_sort_by_code():
    entries = [CbsEntry(code="B", id=2), CbsEntry(code="A", id=1)]
    assert [e.code for e in sort_entries_tree(entries)] == ["A", "B"]


def test_sort_entries_tree_uses_position_when_set():
    entries = [
        CbsEntry(code="B", id=2, position=1),
        CbsEntry(code="A", id=1, position=0),
        CbsEntry(code="C", id=3),  # no position: after positioned ones, by code
    ]
    assert [e.code for e in sort_entries_tree(entries)] == ["A", "B", "C"]


def test_sort_entries_tree_position_orders_siblings_only():
    entries = [
        CbsEntry(code="2", id=1, position=0),
        CbsEntry(code="21", id=2, parent_id=1, position=5),
        CbsEntry(code="22", id=3, parent_id=1, position=4),
    ]
    assert [e.code for e in sort_entries_tree(entries)] == ["2", "22", "21"]


def test_entry_depths():
    entries = [
        CbsEntry(code="2", id=1),
        CbsEntry(code="21", id=2, parent_id=1),
        CbsEntry(code="211", id=3, parent_id=2),
        CbsEntry(code="211.0", id=4, parent_id=3),
        CbsEntry(code="9", id=5),
    ]
    depths = entry_depths(entries)
    assert depths == {1: 0, 2: 1, 3: 2, 4: 3, 5: 0}


def test_every_seed_title_is_in_the_compiled_bkp_catalog():
    """The compiled pinke-bkp catalog covers every BKP seed title.

    Membership is checked in the compiled catalog itself (not via
    ``bkp_tr``) because some translations are identities (e.g. "Gas" stays
    "Gas") and would be indistinguishable from a missing entry.
    """
    import gettext

    from pinke.i18n import BKP_DOMAIN, LOCALE_DIR

    translation = gettext.translation(
        BKP_DOMAIN, localedir=LOCALE_DIR, languages=["en"]
    )
    catalog = translation._catalog  # msgid -> msgstr of the compiled .mo
    titles = {title for _code, title, _parent, _type in _bkp_example_entries()}
    assert titles <= set(catalog), f"missing: {sorted(titles - set(catalog))}"
    assert all(catalog[title] for title in titles)


def test_localized_entry_title_builtin_template():
    """Built-in titles follow the active language; user data is not translated."""
    from pinke.cbs import CbsEntry, CbsTemplate, localized_entry_title
    from pinke.i18n import GERMAN, set_language

    builtin = CbsTemplate(name="SIA BKP", is_builtin=True)
    seed_entry = CbsEntry(code="2", description="Gebäude")
    user_entry = CbsEntry(code="X1", description="Eigener Eintrag")
    user_template = CbsTemplate(name="Mine", is_builtin=False)
    user_template_entry = CbsEntry(code="2", description="Gebäude")

    set_language("en")
    assert localized_entry_title(builtin, seed_entry) == "Building"
    assert localized_entry_title(builtin, user_entry) == "Eigener Eintrag"
    assert localized_entry_title(user_template, user_template_entry) == "Gebäude"

    set_language(GERMAN)
    assert localized_entry_title(builtin, seed_entry) == "Gebäude"
    set_language("en")


def test_localized_entry_label():
    """The localized label combines code and localized title."""
    from pinke.cbs import CbsEntry, CbsTemplate, localized_entry_label

    builtin = CbsTemplate(name="SIA BKP", is_builtin=True)
    entry = CbsEntry(code="2", description="Gebäude")
    assert localized_entry_label(builtin, entry) == "2 — Building"
    empty = CbsEntry(code="X2", description="")
    assert localized_entry_label(builtin, empty) == "X2"


def test_leaf_entry_codes():
    """Only childless entries count as lowest-level codes."""
    from pinke.cbs import leaf_entry_codes

    entries = [
        CbsEntry(code="2", id=1),
        CbsEntry(code="21", id=2, parent_id=1),
        CbsEntry(code="211", id=3, parent_id=2),
        CbsEntry(code="212", id=4, parent_id=2),
        CbsEntry(code="3", id=5),
    ]
    assert leaf_entry_codes(entries) == {"211", "212", "3"}


def _cost_entries():
    """A small hierarchy: 2 -> 21 -> 211, 212; plus top-level 3."""
    return [
        CbsEntry(code="2", description="Building", id=1),
        CbsEntry(code="21", description="Shell", id=2, parent_id=1),
        CbsEntry(code="211", description="Foundation", id=3, parent_id=2),
        CbsEntry(code="212", description="Frame", id=4, parent_id=2),
        CbsEntry(code="3", description="Fit-out", id=5),
    ]


def _cost_item(item_id, code, quantity=1.0, price=10.0, description="work"):
    from pinke.models import LineItem

    return LineItem(
        id=item_id,
        project_id=1,
        description=description,
        quantity=quantity,
        unit_price=price,
        cbs_code=code,
    )


def test_cost_tree_aggregates_and_numbers():
    """Entry rows aggregate their subtree; duplicate codes get numbered."""
    from pinke.cbs import cost_tree

    items = [
        _cost_item(1, "211", quantity=2, price=50.0, description="a"),
        _cost_item(2, "211", quantity=1, price=10.0, description="b"),
        _cost_item(3, "212", quantity=3, price=5.0, description="c"),
    ]
    roots = cost_tree(_cost_entries(), items)
    assert [node.code for node in roots] == ["2"]
    building = roots[0]
    assert building.total == 2 * 50.0 + 10.0 + 3 * 5.0  # 125.0 aggregated
    assert building.legacy is False
    shell = building.children[0]
    assert shell.code == "21"
    assert shell.total == 125.0
    foundation, frame = shell.children
    assert foundation.code == "211"
    assert foundation.total == 110.0
    # two items on one code are numbered in storage order
    assert [display for _item, display in foundation.items] == ["211.01", "211.02"]
    assert [item.description for item, _display in foundation.items] == ["a", "b"]
    assert [display for _item, display in frame.items] == ["212.01"]  # single: numbered 01


def test_cost_tree_shows_only_costed_entries_and_ancestors():
    """Entries without costs in their subtree are not shown."""
    from pinke.cbs import cost_tree

    roots = cost_tree(_cost_entries(), [_cost_item(1, "212")])
    assert [node.code for node in roots] == ["2"]
    shell = roots[0].children[0]
    assert [node.code for node in shell.children] == ["212"]  # 211 omitted


def test_cost_tree_marks_legacy_and_unknown_codes():
    """Items on higher-level or unknown codes are flagged legacy."""
    from pinke.cbs import cost_tree

    roots = cost_tree(
        _cost_entries(),
        [_cost_item(1, "21"), _cost_item(2, "ZZZ")],
    )
    building = roots[0]
    shell = building.children[0]
    assert shell.legacy is True  # entry 21 has children
    assert [display for _item, display in shell.items] == ["21.01"]
    synthetic = roots[1]
    assert synthetic.entry is None and synthetic.code == "ZZZ"
    assert synthetic.legacy is True
    assert synthetic.total == 10.0
