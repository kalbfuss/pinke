"""Portable, identified containers for Pinke projects and CBS templates."""
from __future__ import annotations

import io
import json
import os
import struct
import tempfile
import uuid
import zipfile
from dataclasses import asdict, dataclass, field, is_dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from pinke.cbs import CBS_ENTRY_TYPES

CONTAINER_MAGIC = b"PINKE\r\n\x1a"
"""Eight bytes identifying a Pinke export container."""
CONTAINER_VERSION = 1
"""Version of the outer container framing."""
CONTAINER_HEADER_LENGTH = 18
"""Fixed size of the outer container header in bytes."""
CONTAINER_HEADER = struct.Struct(">8sBBQ")
"""Binary layout: magic, container version, header length, payload length."""
FORMAT_NAME = "pinke-export"
"""Name declared by the JSON manifest."""
FORMAT_VERSION = 1
"""Version of the JSON payload schema."""
MAX_PAYLOAD_BYTES = 64 * 1024 * 1024
"""Largest accepted ZIP payload."""
MAX_JSON_BYTES = 16 * 1024 * 1024
"""Largest accepted individual JSON document."""
MAX_TOTAL_JSON_BYTES = 48 * 1024 * 1024
"""Largest accepted sum of all JSON documents."""
MAX_ZIP_ENTRIES = 16
"""Largest accepted number of ZIP entries."""


class PortabilityError(ValueError):
    """A portable-container error with a stable key and structured fields."""

    def __init__(self, message_key: str, **fields: object) -> None:
        """Initialize an error without coupling the codec to a UI language."""
        self.message_key = message_key
        self.fields = fields
        super().__init__(message_key)


@dataclass
class CurrencyData:
    """Portable currency definition referenced by code."""

    code: str
    symbol: str = ""
    symbol_position: str = "suffix"


@dataclass
class UnitData:
    """Portable unit-of-measure definition referenced by code."""

    code: str
    label: str = ""


@dataclass
class AllocationData:
    """Portable line-item allocation using file-local reference keys."""

    key: int
    quantity: Decimal
    phase_key: int | None = None
    subproject_key: int | None = None


@dataclass
class LineItemData:
    """Portable line item and its owned allocations."""

    key: int
    description: str
    quantity: Decimal
    unit_price: Decimal
    notes: str = ""
    cbs_code: str = ""
    use_unit: bool = True
    unit_code: str | None = None
    currency_code: str | None = None
    total_default: Decimal | None = None
    allocations: list[AllocationData] = field(default_factory=list)


@dataclass
class SubprojectData:
    """Portable subproject using a file-local reference key."""

    key: int
    name: str
    description: str = ""
    position: int | None = None


@dataclass
class PhaseData:
    """Portable project phase using a file-local reference key."""

    key: int
    name: str
    description: str = ""
    position: int | None = None


@dataclass
class ExchangeRateData:
    """Portable exchange rate referenced by currency code."""

    currency_code: str
    buy_price: Decimal
    sell_price: Decimal


@dataclass
class ProjectData:
    """Portable project aggregate with no database-local identity fields."""

    uuid: str
    name: str
    created_at: str
    template_uuid: str | None = None
    sponsor: str = ""
    project_manager: str = ""
    location: str = ""
    description: str = ""
    currency_code: str | None = None
    line_items: list[LineItemData] = field(default_factory=list)
    subprojects: list[SubprojectData] = field(default_factory=list)
    phases: list[PhaseData] = field(default_factory=list)
    exchange_rates: list[ExchangeRateData] = field(default_factory=list)


@dataclass
class CbsEntryData:
    """Portable CBS entry with file-local parents and an optional type key."""

    key: int
    code: str
    description: str = ""
    parent_key: int | None = None
    position: int | None = None
    entry_type: str | None = None


@dataclass
class CbsTemplateData:
    """Portable CBS template and its complete entry hierarchy."""

    uuid: str
    name: str
    is_builtin: bool = False
    entries: list[CbsEntryData] = field(default_factory=list)


@dataclass
class ManifestData:
    """Portable package manifest and its independent format version."""

    kind: str
    format_name: str = FORMAT_NAME
    format_version: int = FORMAT_VERSION
    project_uuid: str | None = None
    template_uuid: str | None = None
    template_included: bool = False
    currency_codes: list[str] = field(default_factory=list)
    unit_codes: list[str] = field(default_factory=list)


@dataclass
class ExportPackageData:
    """Complete neutral package passed between Storage and the codec."""

    manifest: ManifestData
    project: ProjectData | None = None
    template: CbsTemplateData | None = None
    currencies: list[CurrencyData] = field(default_factory=list)
    units: list[UnitData] = field(default_factory=list)


def encode_container_header(payload_length: int) -> bytes:
    """Encode the fixed 18-byte header for a payload of ``payload_length``."""
    if isinstance(payload_length, bool) or not isinstance(payload_length, int):
        raise PortabilityError("invalid_payload_length")
    if not 0 <= payload_length <= 0xFFFFFFFFFFFFFFFF:
        raise PortabilityError("invalid_payload_length")
    return CONTAINER_HEADER.pack(
        CONTAINER_MAGIC,
        CONTAINER_VERSION,
        CONTAINER_HEADER_LENGTH,
        payload_length,
    )


def decode_container_header(header: bytes) -> int:
    """Validate an exact container header and return its payload length."""
    if len(header) != CONTAINER_HEADER_LENGTH:
        raise PortabilityError(
            "invalid_header_length", actual=len(header), expected=CONTAINER_HEADER_LENGTH
        )
    magic, version, header_length, payload_length = CONTAINER_HEADER.unpack(header)
    if magic != CONTAINER_MAGIC:
        raise PortabilityError("invalid_container_magic")
    if version != CONTAINER_VERSION:
        raise PortabilityError("unsupported_container_version", version=version)
    if header_length != CONTAINER_HEADER_LENGTH:
        raise PortabilityError(
            "invalid_header_length", actual=header_length, expected=CONTAINER_HEADER_LENGTH
        )
    return payload_length


def decimal_to_json(value: object, *, field_name: str = "value") -> str:
    """Convert a numeric value to a finite decimal string for JSON."""
    if isinstance(value, bool) or value is None:
        raise PortabilityError("invalid_decimal", field=field_name)
    try:
        decimal = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise PortabilityError("invalid_decimal", field=field_name) from None
    if not decimal.is_finite():
        raise PortabilityError("invalid_decimal", field=field_name)
    return str(decimal)


def decimal_from_json(value: object, *, field_name: str = "value") -> Decimal:
    """Parse a finite decimal string from a JSON value."""
    if not isinstance(value, str):
        raise PortabilityError("invalid_decimal", field=field_name)
    try:
        decimal = Decimal(value)
    except InvalidOperation:
        raise PortabilityError("invalid_decimal", field=field_name) from None
    if not decimal.is_finite():
        raise PortabilityError("invalid_decimal", field=field_name)
    return decimal


def _json_value(value: object) -> Any:
    """Convert dataclasses and numeric values into deterministic JSON values."""
    if is_dataclass(value) and not isinstance(value, type):
        return _json_value(asdict(value))
    if isinstance(value, Decimal):
        return decimal_to_json(value)
    if isinstance(value, float):
        return decimal_to_json(value)
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def encode_json(value: object) -> bytes:
    """Encode a value as deterministic, indented UTF-8 JSON."""
    try:
        text = json.dumps(
            _json_value(value),
            ensure_ascii=False,
            allow_nan=False,
            indent=2,
            sort_keys=True,
        )
    except (TypeError, ValueError) as error:
        raise PortabilityError("invalid_json", reason=str(error)) from error
    return (text + "\n").encode("utf-8")


def _camel_case(name: str) -> str:
    """Convert a dataclass field name to its portable JSON field name."""
    first, *remaining = name.split("_")
    return first + "".join(part[:1].upper() + part[1:] for part in remaining)


def _portable_field_name(name: str) -> str:
    """Return the JSON name, including the CBS entry's explicit ``type`` alias."""
    if name == "entry_type":
        return "type"
    return _camel_case(name)


def _portable_value(value: object) -> Any:
    """Convert neutral data to JSON values with camel-case field names."""
    if is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    if isinstance(value, dict):
        return {
            (
                _portable_field_name(key)
                if isinstance(key, str)
                else key
            ): _portable_value(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_portable_value(item) for item in value]
    if isinstance(value, (Decimal, float)):
        return decimal_to_json(value)
    return value


def _manifest_value(manifest: ManifestData) -> dict[str, object]:
    """Return the explicit manifest schema, including its format name."""
    return {
        "format": manifest.format_name,
        "formatVersion": manifest.format_version,
        "kind": manifest.kind,
        "projectUuid": manifest.project_uuid,
        "templateUuid": manifest.template_uuid,
        "templateIncluded": manifest.template_included,
        "currencyCodes": list(manifest.currency_codes),
        "unitCodes": list(manifest.unit_codes),
    }


def package_documents(package: ExportPackageData) -> dict[str, bytes]:
    """Encode package documents in their fixed ZIP entry order."""
    values: dict[str, object] = {"manifest.json": _manifest_value(package.manifest)}
    if package.project is not None:
        values["project.json"] = _portable_value(package.project)
    if package.template is not None:
        values["cbs-template.json"] = _portable_value(package.template)
    if package.currencies:
        values["currencies.json"] = _portable_value(package.currencies)
    if package.units:
        values["units.json"] = _portable_value(package.units)
    return {name: encode_json(value) for name, value in values.items()}


def _zip_payload(documents: dict[str, bytes]) -> bytes:
    """Build a deterministic ZIP payload from encoded documents."""
    if len(documents) > MAX_ZIP_ENTRIES:
        raise PortabilityError("too_many_entries", maximum=MAX_ZIP_ENTRIES)
    total_size = sum(len(data) for data in documents.values())
    if total_size > MAX_TOTAL_JSON_BYTES:
        raise PortabilityError("json_too_large", maximum=MAX_TOTAL_JSON_BYTES)
    for name, data in documents.items():
        if len(data) > MAX_JSON_BYTES:
            raise PortabilityError(
                "json_too_large", entry=name, maximum=MAX_JSON_BYTES
            )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in documents.items():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            archive.writestr(info, data)
    payload = buffer.getvalue()
    if len(payload) > MAX_PAYLOAD_BYTES:
        raise PortabilityError("payload_too_large", maximum=MAX_PAYLOAD_BYTES)
    return payload


def write_container(path: str | Path, package: ExportPackageData) -> None:
    """Write an identified `.pinke` container atomically to ``path``."""
    destination = Path(path)
    if destination.suffix.lower() != ".pinke":
        raise PortabilityError("invalid_container_suffix", suffix=destination.suffix)
    payload = _zip_payload(package_documents(package))
    header = encode_container_header(len(payload))
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_name = temporary.name
            temporary.write(header)
            temporary.write(payload)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_name, destination)
        temporary_name = None
    finally:
        if temporary_name is not None:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass


def _exact_fields(
    value: object,
    expected: set[str],
    *,
    field_name: str,
    optional: set[str] | None = None,
) -> dict[str, Any]:
    """Require required fields while allowing only declared optional fields."""
    if not isinstance(value, dict):
        raise PortabilityError("invalid_json_type", field=field_name, expected="object")
    actual = set(value)
    optional = optional or set()
    missing = expected - actual
    unexpected = actual - expected - optional
    if missing or unexpected:
        raise PortabilityError(
            "invalid_schema",
            field=field_name,
            missing=sorted(missing),
            unexpected=sorted(unexpected),
        )
    return value


def _array(value: object, *, field_name: str) -> list[Any]:
    """Require a JSON array."""
    if not isinstance(value, list):
        raise PortabilityError("invalid_json_type", field=field_name, expected="array")
    return value


def _string(
    value: object, *, field_name: str, allow_empty: bool = True
) -> str:
    """Require a JSON string, optionally with non-empty content."""
    if not isinstance(value, str) or (not allow_empty and not value):
        raise PortabilityError("invalid_json_type", field=field_name, expected="string")
    return value


def _optional_string(value: object, *, field_name: str) -> str | None:
    """Require a nullable JSON string."""
    if value is None:
        return None
    return _string(value, field_name=field_name)


def _boolean(value: object, *, field_name: str) -> bool:
    """Require a JSON boolean rather than an integer substitute."""
    if not isinstance(value, bool):
        raise PortabilityError("invalid_json_type", field=field_name, expected="boolean")
    return value


def _integer(value: object, *, field_name: str, minimum: int = 0) -> int:
    """Require an integer within its schema range, excluding booleans."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise PortabilityError("invalid_json_type", field=field_name, expected="integer")
    return value


def _optional_integer(
    value: object, *, field_name: str, minimum: int = 0
) -> int | None:
    """Require a nullable integer within its schema range."""
    if value is None:
        return None
    return _integer(value, field_name=field_name, minimum=minimum)


def _uuid(value: object, *, field_name: str) -> str:
    """Require a canonical RFC-4122 UUID version 4 string."""
    text = _string(value, field_name=field_name, allow_empty=False)
    try:
        parsed = uuid.UUID(text)
    except (ValueError, TypeError, AttributeError):
        raise PortabilityError("invalid_uuid", field=field_name) from None
    if (
        parsed.version != 4
        or parsed.variant != uuid.RFC_4122
        or str(parsed) != text
    ):
        raise PortabilityError("invalid_uuid", field=field_name)
    return text


def _optional_uuid(value: object, *, field_name: str) -> str | None:
    """Require a nullable canonical UUID version 4 string."""
    if value is None:
        return None
    return _uuid(value, field_name=field_name)


def _decimal(value: object, *, field_name: str) -> Decimal:
    """Require a finite decimal string at a schema field."""
    return decimal_from_json(value, field_name=field_name)


def _optional_decimal(value: object, *, field_name: str) -> Decimal | None:
    """Require a nullable finite decimal string at a schema field."""
    if value is None:
        return None
    return _decimal(value, field_name=field_name)


def _string_list(value: object, *, field_name: str) -> list[str]:
    """Require an array of unique, non-empty strings."""
    values = [
        _string(item, field_name=field_name, allow_empty=False)
        for item in _array(value, field_name=field_name)
    ]
    if len(set(values)) != len(values):
        raise PortabilityError("duplicate_code", field=field_name)
    return values


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Build a JSON object while rejecting duplicate member names."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PortabilityError("duplicate_json_key", key=key)
        result[key] = value
    return result


def _invalid_json_constant(value: str) -> None:
    """Reject the non-standard NaN and infinity JSON constants."""
    raise PortabilityError("invalid_json", reason=value)


def _decode_json(data: bytes, *, entry: str) -> Any:
    """Decode one UTF-8 JSON document with duplicate and constant checks."""
    try:
        text = data.decode("utf-8")
        return json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_invalid_json_constant,
        )
    except PortabilityError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise PortabilityError("invalid_json", entry=entry, reason=str(error)) from error


def _manifest_from_json(value: object, *, expected_kind: str | None) -> ManifestData:
    """Validate and decode the versioned package manifest."""
    data = _exact_fields(
        value,
        {
            "format",
            "formatVersion",
            "kind",
            "projectUuid",
            "templateUuid",
            "templateIncluded",
            "currencyCodes",
            "unitCodes",
        },
        field_name="manifest",
    )
    format_name = _string(data["format"], field_name="manifest.format")
    if format_name != FORMAT_NAME:
        raise PortabilityError("unsupported_format", format=format_name)
    format_version = _integer(
        data["formatVersion"], field_name="manifest.formatVersion"
    )
    if format_version != FORMAT_VERSION:
        raise PortabilityError(
            "unsupported_format_version", version=format_version
        )
    kind = _string(data["kind"], field_name="manifest.kind", allow_empty=False)
    if kind not in {"project", "template"}:
        raise PortabilityError("invalid_package_kind", kind=kind)
    if expected_kind is not None and kind != expected_kind:
        raise PortabilityError(
            "wrong_package_kind", expected=expected_kind, actual=kind
        )
    project_uuid = _optional_uuid(
        data["projectUuid"], field_name="manifest.projectUuid"
    )
    template_uuid = _optional_uuid(
        data["templateUuid"], field_name="manifest.templateUuid"
    )
    template_included = _boolean(
        data["templateIncluded"], field_name="manifest.templateIncluded"
    )
    currency_codes = _string_list(
        data["currencyCodes"], field_name="manifest.currencyCodes"
    )
    unit_codes = _string_list(data["unitCodes"], field_name="manifest.unitCodes")
    if kind == "project":
        if project_uuid is None:
            raise PortabilityError("invalid_schema", field="manifest.projectUuid")
        if template_included and template_uuid is None:
            raise PortabilityError(
                "broken_reference", field="manifest.templateUuid"
            )
    else:
        if project_uuid is not None or template_uuid is None or not template_included:
            raise PortabilityError("invalid_schema", field="manifest")
        if currency_codes or unit_codes:
            raise PortabilityError("invalid_schema", field="manifest")
    return ManifestData(
        kind=kind,
        format_name=format_name,
        format_version=format_version,
        project_uuid=project_uuid,
        template_uuid=template_uuid,
        template_included=template_included,
        currency_codes=currency_codes,
        unit_codes=unit_codes,
    )


def _expected_entries(manifest: ManifestData) -> set[str]:
    """Return exactly the ZIP entries allowed by a manifest."""
    expected = {"manifest.json"}
    if manifest.kind == "template":
        expected.add("cbs-template.json")
        return expected
    expected.add("project.json")
    if manifest.template_included:
        expected.add("cbs-template.json")
    if manifest.currency_codes:
        expected.add("currencies.json")
    if manifest.unit_codes:
        expected.add("units.json")
    return expected


def _read_container_payload(path: str | Path) -> bytes:
    """Read a payload only after validating its complete outer framing."""
    with Path(path).open("rb") as source:
        header = source.read(CONTAINER_HEADER_LENGTH)
        payload_length = decode_container_header(header)
        if not 4 <= payload_length <= MAX_PAYLOAD_BYTES:
            raise PortabilityError(
                "invalid_payload_length",
                actual=payload_length,
                maximum=MAX_PAYLOAD_BYTES,
            )
        payload = source.read(payload_length)
        if len(payload) != payload_length:
            raise PortabilityError(
                "truncated_payload", expected=payload_length, actual=len(payload)
            )
        if source.read(1):
            raise PortabilityError("trailing_bytes")
    if not payload.startswith(b"PK\x03\x04"):
        raise PortabilityError("invalid_zip_payload")
    return payload


def _read_zip_entry(archive: zipfile.ZipFile, info: zipfile.ZipInfo) -> bytes:
    """Read one size-checked ZIP member without extracting it to disk."""
    if info.flag_bits & 0x1:
        raise PortabilityError("encrypted_entry", entry=info.filename)
    try:
        data = archive.read(info)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as error:
        raise PortabilityError(
            "invalid_zip_payload", entry=info.filename, reason=str(error)
        ) from error
    if len(data) != info.file_size or len(data) > MAX_JSON_BYTES:
        raise PortabilityError("json_too_large", entry=info.filename)
    return data


def _read_zip_documents(
    payload: bytes, *, expected_kind: str | None
) -> tuple[dict[str, bytes], ManifestData]:
    """Validate ZIP members and read only documents allowed by the manifest."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(payload), "r")
    except zipfile.BadZipFile as error:
        raise PortabilityError("invalid_zip_payload", reason=str(error)) from error
    with archive:
        infos = archive.infolist()
        if not infos or len(infos) > MAX_ZIP_ENTRIES:
            raise PortabilityError("too_many_entries", maximum=MAX_ZIP_ENTRIES)
        names = [info.filename for info in infos]
        if len(set(names)) != len(names):
            raise PortabilityError("duplicate_zip_entry")
        if "manifest.json" not in names:
            raise PortabilityError("missing_entry", entry="manifest.json")
        if names[0] != "manifest.json":
            raise PortabilityError("invalid_manifest_order")
        total_size = 0
        for info in infos:
            if info.file_size > MAX_JSON_BYTES:
                raise PortabilityError(
                    "json_too_large", entry=info.filename, maximum=MAX_JSON_BYTES
                )
            total_size += info.file_size
        if total_size > MAX_TOTAL_JSON_BYTES:
            raise PortabilityError("json_too_large", maximum=MAX_TOTAL_JSON_BYTES)
        by_name = {info.filename: info for info in infos}
        manifest_data = _read_zip_entry(archive, by_name["manifest.json"])
        manifest = _manifest_from_json(
            _decode_json(manifest_data, entry="manifest.json"),
            expected_kind=expected_kind,
        )
        expected = _expected_entries(manifest)
        actual = set(names)
        if actual != expected:
            raise PortabilityError(
                "invalid_package_entries",
                missing=sorted(expected - actual),
                unexpected=sorted(actual - expected),
            )
        documents = {"manifest.json": manifest_data}
        for name in sorted(expected - {"manifest.json"}):
            documents[name] = _read_zip_entry(archive, by_name[name])
        return documents, manifest


def _position(value: object, *, field_name: str) -> int | None:
    """Require a nullable, non-negative sibling position."""
    return _optional_integer(value, field_name=field_name, minimum=0)


def _subproject_from_json(value: object) -> SubprojectData:
    """Decode one portable subproject."""
    data = _exact_fields(
        value, {"key", "name", "description", "position"}, field_name="subproject"
    )
    return SubprojectData(
        key=_integer(data["key"], field_name="subproject.key", minimum=1),
        name=_string(data["name"], field_name="subproject.name", allow_empty=False),
        description=_string(
            data["description"], field_name="subproject.description"
        ),
        position=_position(data["position"], field_name="subproject.position"),
    )


def _phase_from_json(value: object) -> PhaseData:
    """Decode one portable project phase."""
    data = _exact_fields(
        value, {"key", "name", "description", "position"}, field_name="phase"
    )
    return PhaseData(
        key=_integer(data["key"], field_name="phase.key", minimum=1),
        name=_string(data["name"], field_name="phase.name", allow_empty=False),
        description=_string(data["description"], field_name="phase.description"),
        position=_position(data["position"], field_name="phase.position"),
    )


def _allocation_from_json(value: object) -> AllocationData:
    """Decode one portable allocation and its file-local references."""
    data = _exact_fields(
        value,
        {"key", "quantity", "phaseKey", "subprojectKey"},
        field_name="allocation",
    )
    return AllocationData(
        key=_integer(data["key"], field_name="allocation.key", minimum=1),
        quantity=_decimal(data["quantity"], field_name="allocation.quantity"),
        phase_key=_optional_integer(
            data["phaseKey"], field_name="allocation.phaseKey", minimum=1
        ),
        subproject_key=_optional_integer(
            data["subprojectKey"], field_name="allocation.subprojectKey", minimum=1
        ),
    )


def _line_item_from_json(value: object) -> LineItemData:
    """Decode one portable line item and its owned allocations."""
    data = _exact_fields(
        value,
        {
            "key",
            "description",
            "quantity",
            "unitPrice",
            "notes",
            "cbsCode",
            "useUnit",
            "unitCode",
            "currencyCode",
            "totalDefault",
            "allocations",
        },
        field_name="lineItem",
    )
    allocations = [
        _allocation_from_json(item)
        for item in _array(data["allocations"], field_name="lineItem.allocations")
    ]
    allocation_keys = [item.key for item in allocations]
    if len(set(allocation_keys)) != len(allocation_keys):
        raise PortabilityError("duplicate_identity", field="allocation.key")
    allocation_pairs = [
        (item.phase_key, item.subproject_key) for item in allocations
    ]
    if len(set(allocation_pairs)) != len(allocation_pairs):
        raise PortabilityError("duplicate_allocation", field="lineItem.allocations")
    return LineItemData(
        key=_integer(data["key"], field_name="lineItem.key", minimum=1),
        description=_string(
            data["description"], field_name="lineItem.description"
        ),
        quantity=_decimal(data["quantity"], field_name="lineItem.quantity"),
        unit_price=_decimal(data["unitPrice"], field_name="lineItem.unitPrice"),
        notes=_string(data["notes"], field_name="lineItem.notes"),
        cbs_code=_string(data["cbsCode"], field_name="lineItem.cbsCode"),
        use_unit=_boolean(data["useUnit"], field_name="lineItem.useUnit"),
        unit_code=_optional_string(data["unitCode"], field_name="lineItem.unitCode"),
        currency_code=_optional_string(
            data["currencyCode"], field_name="lineItem.currencyCode"
        ),
        total_default=_optional_decimal(
            data["totalDefault"], field_name="lineItem.totalDefault"
        ),
        allocations=allocations,
    )


def _exchange_rate_from_json(value: object) -> ExchangeRateData:
    """Decode one portable exchange rate."""
    data = _exact_fields(
        value,
        {"currencyCode", "buyPrice", "sellPrice"},
        field_name="exchangeRate",
    )
    return ExchangeRateData(
        currency_code=_string(
            data["currencyCode"], field_name="exchangeRate.currencyCode", allow_empty=False
        ),
        buy_price=_decimal(data["buyPrice"], field_name="exchangeRate.buyPrice"),
        sell_price=_decimal(data["sellPrice"], field_name="exchangeRate.sellPrice"),
    )


def _project_from_json(value: object, manifest: ManifestData) -> ProjectData:
    """Decode a project aggregate and validate all internal ID references."""
    data = _exact_fields(
        value,
        {
            "uuid",
            "name",
            "createdAt",
            "templateUuid",
            "sponsor",
            "projectManager",
            "location",
            "description",
            "currencyCode",
            "lineItems",
            "subprojects",
            "phases",
            "exchangeRates",
        },
        field_name="project",
    )
    project_uuid = _uuid(data["uuid"], field_name="project.uuid")
    template_uuid = _optional_uuid(
        data["templateUuid"], field_name="project.templateUuid"
    )
    if project_uuid != manifest.project_uuid or template_uuid != manifest.template_uuid:
        raise PortabilityError("identity_mismatch", field="project")
    subprojects = [
        _subproject_from_json(item)
        for item in _array(data["subprojects"], field_name="project.subprojects")
    ]
    phases = [
        _phase_from_json(item)
        for item in _array(data["phases"], field_name="project.phases")
    ]
    line_items = [
        _line_item_from_json(item)
        for item in _array(data["lineItems"], field_name="project.lineItems")
    ]
    exchange_rates = [
        _exchange_rate_from_json(item)
        for item in _array(data["exchangeRates"], field_name="project.exchangeRates")
    ]
    for field_name, values in (
        ("subproject", subprojects),
        ("phase", phases),
        ("lineItem", line_items),
    ):
        keys = [item.key for item in values]
        if len(set(keys)) != len(keys):
            raise PortabilityError("duplicate_identity", field=f"{field_name}.key")
    rate_codes = [item.currency_code for item in exchange_rates]
    if len(set(rate_codes)) != len(rate_codes):
        raise PortabilityError("duplicate_code", field="exchangeRate.currencyCode")
    phase_keys = {item.key for item in phases}
    subproject_keys = {item.key for item in subprojects}
    for item in line_items:
        for allocation in item.allocations:
            if (
                allocation.phase_key is not None
                and allocation.phase_key not in phase_keys
            ) or (
                allocation.subproject_key is not None
                and allocation.subproject_key not in subproject_keys
            ):
                raise PortabilityError(
                    "broken_reference", field="allocation", key=allocation.key
                )
    project = ProjectData(
        uuid=project_uuid,
        name=_string(data["name"], field_name="project.name", allow_empty=False),
        created_at=_string(
            data["createdAt"], field_name="project.createdAt", allow_empty=False
        ),
        template_uuid=template_uuid,
        sponsor=_string(data["sponsor"], field_name="project.sponsor"),
        project_manager=_string(
            data["projectManager"], field_name="project.projectManager"
        ),
        location=_string(data["location"], field_name="project.location"),
        description=_string(data["description"], field_name="project.description"),
        currency_code=_optional_string(
            data["currencyCode"], field_name="project.currencyCode"
        ),
        line_items=line_items,
        subprojects=subprojects,
        phases=phases,
        exchange_rates=exchange_rates,
    )
    required_currencies = {
        code
        for code in [
            project.currency_code,
            *(item.currency_code for item in line_items),
            *(item.currency_code for item in exchange_rates),
        ]
        if code is not None
    }
    required_units = {
        item.unit_code for item in line_items if item.unit_code is not None
    }
    if required_currencies != set(manifest.currency_codes) or required_units != set(
        manifest.unit_codes
    ):
        raise PortabilityError("broken_reference", field="supportingDefinitions")
    return project


def _entry_type_from_json(value: object) -> str | None:
    """Decode a nullable CBS type key, rejecting every unsupported value."""
    if value is None:
        return None
    if not isinstance(value, str) or value not in CBS_ENTRY_TYPES:
        raise PortabilityError("invalid_schema", field="cbsEntry.type")
    return value


def _entry_from_json(value: object) -> CbsEntryData:
    """Decode one portable CBS entry with an optional additive type field."""
    data = _exact_fields(
        value,
        {"key", "code", "description", "parentKey", "position"},
        field_name="cbsEntry",
        optional={"type"},
    )
    return CbsEntryData(
        key=_integer(data["key"], field_name="cbsEntry.key", minimum=1),
        code=_string(data["code"], field_name="cbsEntry.code", allow_empty=False),
        description=_string(data["description"], field_name="cbsEntry.description"),
        parent_key=_optional_integer(
            data["parentKey"], field_name="cbsEntry.parentKey", minimum=1
        ),
        position=_position(data["position"], field_name="cbsEntry.position"),
        entry_type=_entry_type_from_json(data.get("type")),
    )


def _template_from_json(value: object, manifest: ManifestData) -> CbsTemplateData:
    """Decode a CBS template and validate unique codes and parent links."""
    data = _exact_fields(
        value,
        {"uuid", "name", "isBuiltin", "entries"},
        field_name="cbsTemplate",
    )
    template_uuid = _uuid(data["uuid"], field_name="cbsTemplate.uuid")
    if template_uuid != manifest.template_uuid:
        raise PortabilityError("identity_mismatch", field="cbsTemplate")
    entries = [
        _entry_from_json(item)
        for item in _array(data["entries"], field_name="cbsTemplate.entries")
    ]
    keys = [entry.key for entry in entries]
    codes = [entry.code for entry in entries]
    if len(set(keys)) != len(keys):
        raise PortabilityError("duplicate_identity", field="cbsEntry.key")
    if len(set(codes)) != len(codes):
        raise PortabilityError("duplicate_code", field="cbsEntry.code")
    parents = {entry.key: entry.parent_key for entry in entries}
    for entry in entries:
        if entry.parent_key is not None and entry.parent_key not in parents:
            raise PortabilityError(
                "broken_reference", field="cbsEntry.parentKey", key=entry.key
            )
    states: dict[int, int] = {}

    def visit(key: int) -> None:
        """Detect a parent cycle with a depth-first three-state traversal."""
        if states.get(key) == 1:
            raise PortabilityError("broken_reference", field="cbsEntry.parentKey")
        if states.get(key) == 2:
            return
        states[key] = 1
        parent = parents[key]
        if parent is not None:
            visit(parent)
        states[key] = 2

    for key in parents:
        visit(key)
    return CbsTemplateData(
        uuid=template_uuid,
        name=_string(
            data["name"], field_name="cbsTemplate.name", allow_empty=False
        ),
        is_builtin=_boolean(data["isBuiltin"], field_name="cbsTemplate.isBuiltin"),
        entries=entries,
    )


def _currencies_from_json(value: object, manifest: ManifestData) -> list[CurrencyData]:
    """Decode currency definitions and match them to manifest references."""
    values = _array(value, field_name="currencies")
    currencies: list[CurrencyData] = []
    for item in values:
        data = _exact_fields(
            item,
            {"code", "symbol", "symbolPosition"},
            field_name="currency",
        )
        symbol_position = _string(
            data["symbolPosition"], field_name="currency.symbolPosition"
        )
        if symbol_position not in {"prefix", "suffix"}:
            raise PortabilityError("invalid_symbol_position")
        currencies.append(
            CurrencyData(
                code=_string(
                    data["code"], field_name="currency.code", allow_empty=False
                ),
                symbol=_string(data["symbol"], field_name="currency.symbol"),
                symbol_position=symbol_position,
            )
        )
    codes = [item.code for item in currencies]
    if len(set(codes)) != len(codes):
        raise PortabilityError("duplicate_code", field="currency.code")
    if set(codes) != set(manifest.currency_codes):
        raise PortabilityError("broken_reference", field="currencies")
    return currencies


def _units_from_json(value: object, manifest: ManifestData) -> list[UnitData]:
    """Decode unit definitions and match them to manifest references."""
    values = _array(value, field_name="units")
    units: list[UnitData] = []
    for item in values:
        data = _exact_fields(item, {"code", "label"}, field_name="unit")
        units.append(
            UnitData(
                code=_string(data["code"], field_name="unit.code", allow_empty=False),
                label=_string(data["label"], field_name="unit.label"),
            )
        )
    codes = [item.code for item in units]
    if len(set(codes)) != len(codes):
        raise PortabilityError("duplicate_code", field="unit.code")
    if set(codes) != set(manifest.unit_codes):
        raise PortabilityError("broken_reference", field="units")
    return units


def read_container(
    path: str | Path, *, expected_kind: str | None = None
) -> ExportPackageData:
    """Read and fully validate a Pinke container without any database writes."""
    if expected_kind not in {None, "project", "template"}:
        raise ValueError(f"Unknown package kind: {expected_kind}")
    payload = _read_container_payload(path)
    documents, manifest = _read_zip_documents(payload, expected_kind=expected_kind)
    project = None
    template = None
    currencies: list[CurrencyData] = []
    units: list[UnitData] = []
    if "project.json" in documents:
        project = _project_from_json(
            _decode_json(documents["project.json"], entry="project.json"), manifest
        )
    if "cbs-template.json" in documents:
        template = _template_from_json(
            _decode_json(documents["cbs-template.json"], entry="cbs-template.json"),
            manifest,
        )
    if "currencies.json" in documents:
        currencies = _currencies_from_json(
            _decode_json(documents["currencies.json"], entry="currencies.json"),
            manifest,
        )
    if "units.json" in documents:
        units = _units_from_json(
            _decode_json(documents["units.json"], entry="units.json"), manifest
        )
    if (
        project is not None
        and template is not None
        and project.uuid == template.uuid
    ):
        raise PortabilityError("duplicate_identity", field="packageUuid")
    return ExportPackageData(
        manifest=manifest,
        project=project,
        template=template,
        currencies=currencies,
        units=units,
    )
