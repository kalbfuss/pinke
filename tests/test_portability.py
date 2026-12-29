"""Tests for the portable Pinke container codec."""
import io
import json
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest

from pinke import portability
from pinke.portability import (
    CONTAINER_HEADER_LENGTH,
    CONTAINER_MAGIC,
    CONTAINER_VERSION,
    FORMAT_NAME,
    FORMAT_VERSION,
    AllocationData,
    CbsEntryData,
    CbsTemplateData,
    CurrencyData,
    ExchangeRateData,
    ExportPackageData,
    LineItemData,
    ManifestData,
    PhaseData,
    PortabilityError,
    ProjectData,
    SubprojectData,
    UnitData,
    decode_container_header,
    decimal_from_json,
    decimal_to_json,
    encode_container_header,
    encode_json,
    package_documents,
    read_container,
    write_container,
)


def test_container_header_has_exact_layout_and_big_endian_length():
    """The header contains the confirmed bytes and unsigned big-endian length."""
    payload_length = 0x0102030405060708

    header = encode_container_header(payload_length)

    assert len(header) == CONTAINER_HEADER_LENGTH == 18
    assert header[:8] == CONTAINER_MAGIC == bytes.fromhex("50 49 4e 4b 45 0d 0a 1a")
    assert header[8] == CONTAINER_VERSION == 1
    assert header[9] == CONTAINER_HEADER_LENGTH
    assert header[10:18] == bytes.fromhex("01 02 03 04 05 06 07 08")
    assert decode_container_header(header) == payload_length


def test_json_encoding_is_deterministic_utf8_and_uses_decimal_strings():
    """JSON output is repeatable, readable, Unicode-preserving, and decimal-safe."""
    value = {"z": Decimal("1.20"), "a": "Grüße", "ratio": 0.5}

    encoded = encode_json(value)

    assert encoded == (
        '{\n  "a": "Grüße",\n  "ratio": "0.5",\n  "z": "1.20"\n}\n'
    ).encode("utf-8")
    assert encode_json(value) == encoded
    assert decimal_from_json('"1.20"'.strip('"')) == Decimal("1.20")


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_numbers_are_rejected(value):
    """NaN and infinities never enter a portable JSON document."""
    with pytest.raises(PortabilityError) as caught:
        decimal_to_json(value)

    assert caught.value.message_key == "invalid_decimal"
    with pytest.raises(PortabilityError):
        encode_json({"value": value})


def test_manifest_version_and_file_local_reference_keys_are_explicit():
    """Neutral data separates format version 1 from database-local references."""
    manifest = ManifestData(kind="project", project_uuid="project-uuid")
    item = LineItemData(
        key=41,
        description="Item",
        quantity=Decimal("2"),
        unit_price=Decimal("3.5"),
        allocations=[AllocationData(key=73, quantity=Decimal("2"), phase_key=9)],
    )

    assert manifest.format_name == FORMAT_NAME == "pinke-export"
    assert manifest.format_version == FORMAT_VERSION == 1
    assert item.key == 41
    assert item.allocations[0].key == 73
    assert item.allocations[0].phase_key == 9


def _complete_package() -> ExportPackageData:
    """Build a complete project package shared by codec tests."""
    template = CbsTemplateData(
        uuid="437799a5-4f6b-4692-8bac-90b16c5961e5",
        name="SIA BKP",
        is_builtin=True,
        entries=[
            CbsEntryData(key=1, code="1", description="Hauptgruppe"),
            CbsEntryData(
                key=2,
                code="1.1",
                description="Untergruppe",
                parent_key=1,
                position=0,
            ),
        ],
    )
    project = ProjectData(
        uuid="123e4567-e89b-42d3-a456-426614174000",
        name="Projekt",
        created_at="2026-01-02T03:04:05+00:00",
        template_uuid=template.uuid,
        sponsor="Sponsor",
        project_manager="Manager",
        location="Bern",
        description="Beschreibung",
        currency_code="CHF",
        line_items=[
            LineItemData(
                key=11,
                description="Position",
                notes="Notiz",
                quantity=Decimal("2.5"),
                unit_price=Decimal("100.25"),
                cbs_code="1.1",
                unit_code="day",
                currency_code="GBP",
                total_default=Decimal("251.00"),
                allocations=[
                    AllocationData(
                        key=12,
                        quantity=Decimal("2.5"),
                        phase_key=21,
                        subproject_key=31,
                    )
                ],
            )
        ],
        subprojects=[SubprojectData(key=31, name="Teil", position=0)],
        phases=[PhaseData(key=21, name="Phase", position=0)],
        exchange_rates=[
            ExchangeRateData(
                currency_code="GBP",
                buy_price=Decimal("0.95"),
                sell_price=Decimal("0.94"),
            )
        ],
    )
    manifest = ManifestData(
        kind="project",
        project_uuid=project.uuid,
        template_uuid=template.uuid,
        template_included=True,
        currency_codes=["CHF", "GBP"],
        unit_codes=["day"],
    )
    return ExportPackageData(
        manifest=manifest,
        project=project,
        template=template,
        currencies=[
            CurrencyData(code="CHF", symbol="", symbol_position="suffix"),
            CurrencyData(code="GBP", symbol="£", symbol_position="prefix"),
        ],
        units=[UnitData(code="day", label="Work days")],
    )


def test_write_container_prefixes_header_and_writes_fixed_zip_entries(tmp_path):
    """A container contains its exact framing and deterministic document order."""
    destination = tmp_path / "project.pinke"
    package = _complete_package()

    write_container(destination, package)

    raw = destination.read_bytes()
    payload_length = decode_container_header(raw[:CONTAINER_HEADER_LENGTH])
    assert len(raw) == CONTAINER_HEADER_LENGTH + payload_length
    assert raw[CONTAINER_HEADER_LENGTH : CONTAINER_HEADER_LENGTH + 4] == b"PK\x03\x04"
    with zipfile.ZipFile(io.BytesIO(raw[CONTAINER_HEADER_LENGTH:])) as archive:
        assert archive.namelist() == [
            "manifest.json",
            "project.json",
            "cbs-template.json",
            "currencies.json",
            "units.json",
        ]
        manifest = json.loads(archive.read("manifest.json"))
        project = json.loads(archive.read("project.json"))
    assert manifest["format"] == "pinke-export"
    assert manifest["formatVersion"] == 1
    assert manifest["templateIncluded"] is True
    assert project["lineItems"][0]["quantity"] == "2.5"
    assert project["lineItems"][0]["allocations"][0]["phaseKey"] == 21

    second = tmp_path / "second.pinke"
    write_container(second, package)
    assert second.read_bytes() == raw
    assert list(package_documents(package)) == [
        "manifest.json",
        "project.json",
        "cbs-template.json",
        "currencies.json",
        "units.json",
    ]


def test_write_container_failure_preserves_destination_and_cleans_temporary_file(
    tmp_path, monkeypatch
):
    """A failed atomic replacement leaves the old destination and no temporary file."""
    destination = tmp_path / "project.pinke"
    destination.write_bytes(b"existing")

    def fail_replace(source, target):
        """Simulate an operating-system replacement failure."""
        raise OSError("replace failed")

    monkeypatch.setattr(portability.os, "replace", fail_replace)

    with pytest.raises(OSError, match="replace failed"):
        write_container(destination, _complete_package())

    assert destination.read_bytes() == b"existing"
    assert list(tmp_path.iterdir()) == [destination]


def test_write_container_requires_pinke_suffix(tmp_path):
    """The codec refuses to create an export with a different container suffix."""
    with pytest.raises(PortabilityError) as caught:
        write_container(tmp_path / "project.zip", _complete_package())

    assert caught.value.message_key == "invalid_container_suffix"


def _template_package() -> ExportPackageData:
    """Build a template-only package for kind and hierarchy tests."""
    template = _complete_package().template
    return ExportPackageData(
        manifest=ManifestData(
            kind="template",
            template_uuid=template.uuid,
            template_included=True,
        ),
        template=template,
    )


def _typed_template_package() -> ExportPackageData:
    """Build a template containing every entry type and an unassigned entry."""
    template = CbsTemplateData(
        uuid="223e4567-e89b-42d3-a456-426614174000",
        name="Typed",
        entries=[
            CbsEntryData(key=1, code="A", position=0, entry_type="direct"),
            CbsEntryData(key=2, code="B", position=1, entry_type="indirect"),
            CbsEntryData(key=3, code="C", position=2, entry_type="reserves"),
            CbsEntryData(key=4, code="D", position=3),
        ],
    )
    return ExportPackageData(
        manifest=ManifestData(
            kind="template",
            template_uuid=template.uuid,
            template_included=True,
        ),
        template=template,
    )


def _write_documents(
    path,
    items: list[tuple[str, bytes]],
    *,
    header: bytes | None = None,
    trailing: bytes = b"",
    include_header: bool = True,
) -> bytes:
    """Create test containers independently with the standard ZIP writer."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in items:
            archive.writestr(name, data)
    payload = buffer.getvalue()
    if include_header:
        framing = encode_container_header(len(payload)) if header is None else header
        path.write_bytes(framing + payload + trailing)
    else:
        path.write_bytes(payload + trailing)
    return payload


def _update_json(documents: dict[str, bytes], name: str, update) -> None:
    """Mutate one decoded test document and encode it again as JSON."""
    value = json.loads(documents[name])
    update(value)
    documents[name] = json.dumps(value, ensure_ascii=False).encode("utf-8")


def test_read_container_round_trip_and_package_kind(tmp_path):
    """Valid project and template containers decode to their neutral aggregates."""
    project_path = tmp_path / "project.pinke"
    write_container(project_path, _complete_package())
    template_path = tmp_path / "template.pinke"
    write_container(template_path, _template_package())

    project = read_container(project_path, expected_kind="project")
    template = read_container(template_path, expected_kind="template")

    assert project == _complete_package()
    assert template == _template_package()
    with pytest.raises(PortabilityError) as caught:
        read_container(project_path, expected_kind="template")
    assert caught.value.message_key == "wrong_package_kind"


def test_cbs_entry_types_emit_type_and_round_trip(tmp_path):
    """Every type and null use the explicit JSON name ``type``."""
    package = _typed_template_package()
    path = tmp_path / "typed.pinke"
    write_container(path, package)

    with zipfile.ZipFile(
        io.BytesIO(path.read_bytes()[CONTAINER_HEADER_LENGTH:])
    ) as archive:
        document = json.loads(archive.read("cbs-template.json"))
    assert [entry["type"] for entry in document["entries"]] == [
        "direct",
        "indirect",
        "reserves",
        None,
    ]
    assert all("entryType" not in entry for entry in document["entries"])
    assert read_container(path, expected_kind="template") == package


def test_cbs_entry_type_is_optional_when_reading_older_archives(tmp_path):
    """A version-1 archive without the additive field decodes as unassigned."""
    documents = package_documents(_typed_template_package())

    def remove_types(value):
        """Remove the new field from every entry to simulate an old archive."""
        for entry in value["entries"]:
            entry.pop("type")

    _update_json(documents, "cbs-template.json", remove_types)
    path = tmp_path / "older.pinke"
    _write_documents(path, list(documents.items()))

    package = read_container(path, expected_kind="template")
    assert [entry.entry_type for entry in package.template.entries] == [None] * 4
    assert [entry.code for entry in package.template.entries] == ["A", "B", "C", "D"]


@pytest.mark.parametrize("entry_type", ["Direct", "", 1, False, [], {}])
def test_cbs_entry_type_rejects_invalid_portable_values(tmp_path, entry_type):
    """Unsupported keys and non-string values fail during container decoding."""
    documents = package_documents(_typed_template_package())

    def mutate(value):
        """Replace the first entry's type with the invalid test value."""
        value["entries"][0]["type"] = entry_type

    _update_json(documents, "cbs-template.json", mutate)
    path = tmp_path / "invalid-type.pinke"
    _write_documents(path, list(documents.items()))

    with pytest.raises(PortabilityError) as caught:
        read_container(path, expected_kind="template")
    assert caught.value.message_key == "invalid_schema"
    assert caught.value.fields["field"] == "cbsEntry.type"


def test_cbs_entry_rejects_unknown_type_aliases_and_fields(tmp_path):
    """Only the documented optional ``type`` field extends the entry schema."""
    documents = package_documents(_typed_template_package())

    def mutate(value):
        """Add an unknown camel-case alias to the first entry."""
        value["entries"][0]["entryType"] = "direct"

    _update_json(documents, "cbs-template.json", mutate)
    path = tmp_path / "unknown-type-field.pinke"
    _write_documents(path, list(documents.items()))

    with pytest.raises(PortabilityError) as caught:
        read_container(path, expected_kind="template")
    assert caught.value.message_key == "invalid_schema"
    assert caught.value.fields["unexpected"] == ["entryType"]


@pytest.mark.parametrize(
    ("mutation", "message_key"),
    [
        ("magic", "invalid_container_magic"),
        ("version", "unsupported_container_version"),
        ("header_length", "invalid_header_length"),
        ("short_payload", "truncated_payload"),
        ("long_payload", "trailing_bytes"),
        ("trailing", "trailing_bytes"),
        ("short_header", "invalid_header_length"),
    ],
)
def test_read_container_rejects_invalid_framing(tmp_path, mutation, message_key):
    """Every invalid outer framing is rejected before ZIP processing."""
    source = tmp_path / "source.pinke"
    write_container(source, _complete_package())
    raw = bytearray(source.read_bytes())
    payload_length = len(raw) - CONTAINER_HEADER_LENGTH
    if mutation == "magic":
        raw[0] ^= 0xFF
    elif mutation == "version":
        raw[8] = 2
    elif mutation == "header_length":
        raw[9] = 17
    elif mutation == "short_payload":
        raw[10:18] = (payload_length + 1).to_bytes(8, "big")
    elif mutation == "long_payload":
        raw[10:18] = (payload_length - 1).to_bytes(8, "big")
    elif mutation == "trailing":
        raw.extend(b"trailing")
    elif mutation == "short_header":
        raw = raw[:10]
    destination = tmp_path / f"{mutation}.pinke"
    destination.write_bytes(raw)

    with pytest.raises(PortabilityError) as caught:
        read_container(destination)

    assert caught.value.message_key == message_key


def test_read_container_rejects_plain_zip_and_invalid_zip_payload(tmp_path):
    """A normal ZIP and a broken payload are not accepted as Pinke containers."""
    source = tmp_path / "source.pinke"
    write_container(source, _complete_package())
    payload = source.read_bytes()[CONTAINER_HEADER_LENGTH:]
    plain_zip = tmp_path / "plain.pinke"
    plain_zip.write_bytes(payload)
    invalid_zip = tmp_path / "invalid.pinke"
    broken_payload = b"PK\x03\x04not-a-zip"
    invalid_zip.write_bytes(encode_container_header(len(broken_payload)) + broken_payload)

    for path in (plain_zip, invalid_zip):
        with pytest.raises(PortabilityError) as caught:
            read_container(path)
        assert caught.value.message_key in {
            "invalid_container_magic",
            "invalid_zip_payload",
        }


@pytest.mark.parametrize(
    ("mutation", "message_key"),
    [
        ("format", "unsupported_format"),
        ("version", "unsupported_format_version"),
        ("missing", "missing_entry"),
        ("unexpected", "invalid_package_entries"),
        ("duplicate_json", "duplicate_json_key"),
        ("malformed", "invalid_json"),
        ("order", "invalid_manifest_order"),
    ],
)
def test_read_container_rejects_invalid_manifest_and_entries(
    tmp_path, mutation, message_key
):
    """Manifest schema, JSON, entry, and ordering failures are defensive."""
    documents = package_documents(_complete_package())
    items = list(documents.items())
    if mutation == "format":
        _update_json(documents, "manifest.json", lambda value: value.update(format="other"))
    elif mutation == "version":
        _update_json(
            documents, "manifest.json", lambda value: value.update(formatVersion=2)
        )
    elif mutation == "missing":
        documents.pop("manifest.json")
    elif mutation == "unexpected":
        documents["../escaped-pinke-test"] = b"{}"
    elif mutation == "duplicate_json":
        documents["manifest.json"] = b'{"format":"pinke-export","format":"pinke-export"}'
    elif mutation == "malformed":
        documents["manifest.json"] = b"{not-json"
    items = list(documents.items())
    if mutation == "order":
        items.reverse()
    destination = tmp_path / f"{mutation}.pinke"
    _write_documents(destination, items)

    with pytest.raises(PortabilityError) as caught:
        read_container(destination)

    assert caught.value.message_key == message_key
    assert not (tmp_path.parent / "escaped-pinke-test").exists()


@pytest.mark.filterwarnings("ignore:Duplicate name:UserWarning")
def test_read_container_rejects_duplicate_zip_names(tmp_path):
    """Duplicate ZIP members are rejected before any document is applied."""
    documents = package_documents(_complete_package())
    items = list(documents.items())
    items.append(("project.json", documents["project.json"]))
    destination = tmp_path / "duplicate.pinke"
    _write_documents(destination, items)

    with pytest.raises(PortabilityError) as caught:
        read_container(destination)

    assert caught.value.message_key == "duplicate_zip_entry"


@pytest.mark.parametrize(
    ("mutation", "message_key"),
    [
        ("invalid_uuid", "invalid_uuid"),
        ("identity_mismatch", "identity_mismatch"),
        ("numeric_decimal", "invalid_decimal"),
        ("nan_decimal", "invalid_decimal"),
        ("duplicate_item", "duplicate_identity"),
        ("broken_phase", "broken_reference"),
        ("duplicate_allocation", "duplicate_allocation"),
        ("supporting", "broken_reference"),
        ("extra_field", "invalid_schema"),
        ("wrong_type", "invalid_json_type"),
        ("duplicate_rate", "duplicate_code"),
        ("negative_position", "invalid_json_type"),
    ],
)
def test_read_container_rejects_invalid_project_schema_and_references(
    tmp_path, mutation, message_key
):
    """Project JSON types, decimals, identities, and references are validated."""
    documents = package_documents(_complete_package())

    def mutate(value):
        """Apply one numbered project-schema mutation."""
        if mutation == "invalid_uuid":
            value["uuid"] = "not-a-uuid"
        elif mutation == "identity_mismatch":
            value["uuid"] = "123e4567-e89b-42d3-a456-426614174001"
        elif mutation == "numeric_decimal":
            value["lineItems"][0]["quantity"] = 2.5
        elif mutation == "nan_decimal":
            value["lineItems"][0]["quantity"] = "NaN"
        elif mutation == "duplicate_item":
            value["lineItems"].append(value["lineItems"][0].copy())
        elif mutation == "broken_phase":
            value["lineItems"][0]["allocations"][0]["phaseKey"] = 999
        elif mutation == "duplicate_allocation":
            allocation = value["lineItems"][0]["allocations"][0].copy()
            allocation["key"] = 99
            value["lineItems"][0]["allocations"].append(allocation)
        elif mutation == "extra_field":
            value["unexpected"] = True
        elif mutation == "wrong_type":
            value["lineItems"] = {}
        elif mutation == "duplicate_rate":
            value["exchangeRates"].append(value["exchangeRates"][0].copy())
        elif mutation == "negative_position":
            value["subprojects"][0]["position"] = -1

    _update_json(documents, "project.json", mutate)
    if mutation == "supporting":
        _update_json(
            documents,
            "manifest.json",
            lambda value: value.update(currencyCodes=["CHF"]),
        )
    destination = tmp_path / f"project-{mutation}.pinke"
    _write_documents(destination, list(documents.items()))

    with pytest.raises(PortabilityError) as caught:
        read_container(destination)

    assert caught.value.message_key == message_key


@pytest.mark.parametrize(
    ("mutation", "message_key"),
    [
        ("duplicate_code", "duplicate_code"),
        ("duplicate_key", "duplicate_identity"),
        ("missing_parent", "broken_reference"),
        ("cycle", "broken_reference"),
        ("builtin_type", "invalid_json_type"),
        ("identity_mismatch", "identity_mismatch"),
    ],
)
def test_read_container_rejects_invalid_template_hierarchies(
    tmp_path, mutation, message_key
):
    """CBS codes, keys, UUIDs, types, and parent cycles are validated."""
    documents = package_documents(_template_package())

    def mutate(value):
        """Apply one numbered template-schema mutation."""
        entries = value["entries"]
        if mutation == "duplicate_code":
            entries[1]["code"] = entries[0]["code"]
        elif mutation == "duplicate_key":
            entries[1]["key"] = entries[0]["key"]
        elif mutation == "missing_parent":
            entries[1]["parentKey"] = 999
        elif mutation == "cycle":
            entries[0]["parentKey"] = entries[1]["key"]
        elif mutation == "builtin_type":
            value["isBuiltin"] = 1
        elif mutation == "identity_mismatch":
            value["uuid"] = "123e4567-e89b-42d3-a456-426614174001"

    _update_json(documents, "cbs-template.json", mutate)
    destination = tmp_path / f"template-{mutation}.pinke"
    _write_documents(destination, list(documents.items()))

    with pytest.raises(PortabilityError) as caught:
        read_container(destination)

    assert caught.value.message_key == message_key


def test_read_container_rejects_duplicate_project_and_template_uuid(tmp_path):
    """Two different exported objects may not share one package identity."""
    documents = package_documents(_complete_package())
    project_uuid = json.loads(documents["project.json"])["uuid"]
    _update_json(
        documents, "manifest.json", lambda value: value.update(templateUuid=project_uuid)
    )
    _update_json(
        documents, "project.json", lambda value: value.update(templateUuid=project_uuid)
    )
    _update_json(
        documents, "cbs-template.json", lambda value: value.update(uuid=project_uuid)
    )
    destination = tmp_path / "duplicate-identity.pinke"
    _write_documents(destination, list(documents.items()))

    with pytest.raises(PortabilityError) as caught:
        read_container(destination)

    assert caught.value.message_key == "duplicate_identity"


@pytest.mark.parametrize(
    ("limit", "message_key"),
    [
        ("MAX_ZIP_ENTRIES", "too_many_entries"),
        ("MAX_JSON_BYTES", "json_too_large"),
        ("MAX_TOTAL_JSON_BYTES", "json_too_large"),
        ("MAX_PAYLOAD_BYTES", "invalid_payload_length"),
    ],
)
def test_read_container_enforces_resource_limits(tmp_path, monkeypatch, limit, message_key):
    """Entry, document, total JSON, and payload limits are enforced while reading."""
    destination = tmp_path / "limits.pinke"
    write_container(destination, _complete_package())
    monkeypatch.setattr(portability, limit, 1)

    with pytest.raises(PortabilityError) as caught:
        read_container(destination)

    assert caught.value.message_key == message_key


def test_read_container_rejects_missing_required_project_document(tmp_path):
    """A manifest without its required project document is incomplete."""
    documents = package_documents(_complete_package())
    documents.pop("project.json")
    destination = tmp_path / "missing-project.pinke"
    _write_documents(destination, list(documents.items()))

    with pytest.raises(PortabilityError) as caught:
        read_container(destination)

    assert caught.value.message_key == "invalid_package_entries"
    assert caught.value.fields["missing"] == ["project.json"]


FIXTURE_DIRECTORY = Path(__file__).parent / "fixtures" / "portability"
"""Checked-in binary containers used as independent golden fixtures."""


@pytest.mark.parametrize(
    ("filename", "factory"),
    [
        ("project-with-template.pinke", _complete_package),
        ("hierarchical-template.pinke", _template_package),
    ],
    ids=["project", "template"],
)
@pytest.mark.slow
def test_binary_golden_fixtures_round_trip_and_match_deterministic_bytes(
    filename, factory, tmp_path
):
    """Golden containers preserve framing, aggregate data, and exact bytes."""
    fixture = FIXTURE_DIRECTORY / filename
    raw = fixture.read_bytes()
    payload_length = decode_container_header(raw[:CONTAINER_HEADER_LENGTH])

    assert raw[:8] == CONTAINER_MAGIC
    assert len(raw) == CONTAINER_HEADER_LENGTH + payload_length
    assert raw[CONTAINER_HEADER_LENGTH : CONTAINER_HEADER_LENGTH + 4] == b"PK\x03\x04"
    assert read_container(fixture) == factory()

    regenerated = tmp_path / filename
    write_container(regenerated, factory())
    assert regenerated.read_bytes() == raw


@pytest.mark.slow
def test_project_golden_fixture_preserves_decimals_and_custom_definitions():
    """The project fixture retains decimal scale and custom GBP/day definitions."""
    package = read_container(FIXTURE_DIRECTORY / "project-with-template.pinke")

    assert package.project is not None
    item = package.project.line_items[0]
    assert item.quantity == Decimal("2.5")
    assert str(item.total_default) == "251.00"
    assert item.allocations[0].phase_key == 21
    assert item.allocations[0].subproject_key == 31
    assert package.currencies[1] == CurrencyData(
        code="GBP", symbol="£", symbol_position="prefix"
    )
    assert package.units == [UnitData(code="day", label="Work days")]


@pytest.mark.slow
def test_template_golden_fixture_preserves_parent_and_position():
    """The template fixture retains its file-local parent link and sibling order."""
    package = read_container(FIXTURE_DIRECTORY / "hierarchical-template.pinke")

    assert package.template is not None
    child = package.template.entries[1]
    assert child.parent_key == package.template.entries[0].key
    assert child.position == 0
