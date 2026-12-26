"""Tests for the CBS model dataclasses, tree helpers, and the BKP seed data."""
from pinke.bkp_seed import BKP_SEED_ENTRIES
from pinke.cbs import (
    DEFAULT_TEMPLATE_NAME,
    CbsEntry,
    CbsTemplate,
    entry_depths,
    sort_entries_tree,
)


def test_bkp_seed_is_the_full_edict_hierarchy():
    """The bundled BKP seed is the full edict.ch listing: 917 entries, 4 levels."""
    assert len(BKP_SEED_ENTRIES) == 917
    codes = [code for code, _title, _parent in BKP_SEED_ENTRIES]
    assert len(set(codes)) == len(codes)
    assert all(title for _code, title, _parent in BKP_SEED_ENTRIES)
    assert DEFAULT_TEMPLATE_NAME == "SIA BKP"
    # main chapters 0-5 and 9 are top-level
    roots = [code for code, _title, parent in BKP_SEED_ENTRIES if parent is None]
    assert roots == ["0", "1", "2", "3", "4", "5", "9"]
    # every parent code exists and is listed before its children
    seen = set()
    for code, _title, parent in BKP_SEED_ENTRIES:
        if parent is not None:
            assert parent in seen
        seen.add(code)
    # spot-check a known chain: 2 -> 21 -> 211 -> 211.0
    by_code = {code: (title, parent) for code, title, parent in BKP_SEED_ENTRIES}
    assert by_code["2"] == ("Gebäude", None)
    assert by_code["21"] == ("Rohbau 1", "2")
    assert by_code["211"] == ("Baumeisterarbeiten", "21")
    assert by_code["211.1"] == ("Gerüste", "211")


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
    titles = {title for _code, title, _parent in BKP_SEED_ENTRIES}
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
