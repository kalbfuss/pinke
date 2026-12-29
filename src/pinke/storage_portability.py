"""ORM aggregate mapping for portable Pinke export and import packages."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from pinke.bkp_seed import BKP_SEED_ENTRIES
from pinke.cbs import BUILTIN_SIA_BKP_UUID, BUILTIN_TEMPLATE_DESCRIPTION
from pinke.i18n import trf
from pinke.models import manual_order_key
from pinke.portability import (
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
    read_container,
)
from pinke.storage import (
    CbsEntryRow,
    CbsTemplateRow,
    CurrencyRow,
    ExchangeRateRow,
    FolderRow,
    LineItemAllocationRow,
    LineItemRow,
    PhaseRow,
    ProjectRow,
    SubprojectRow,
    UnitRow,
)
from pinke.validation import ValidationError, require_entry_type

if TYPE_CHECKING:
    from pinke.storage import Storage

EXAMPLES_FOLDER_NAME = "Examples"
"""Name of the overview folders the bundled examples are imported into."""

TEMPLATE_EXAMPLES_SUBDIR = "cbs templates"
"""Subfolder of ``<workspace>/examples`` holding the CBS template containers."""

PROJECT_EXAMPLES_SUBDIR = "projects"
"""Subfolder of ``<workspace>/examples`` holding the project containers."""


def default_examples_dir() -> Path:
    """The workspace examples folder ``<workspace>/examples``.

    Resolved relative to the package: for the source/editable install the
    package lives in ``<workspace>/src/pinke``, so the workspace root is two
    levels up from this file.
    """
    return Path(__file__).resolve().parents[2] / "examples"


def install_examples(storage: "Storage", examples_dir: Path) -> list[str]:
    """Import the bundled examples into a still-empty database.

    Runs once per database: when the database has no projects, templates, or
    folders yet, every ``*.pinke`` template container in
    ``<examples_dir>/cbs templates`` is imported into a template folder
    "Examples", and then every project container in ``<examples_dir>/projects``
    into a project folder "Examples" (templates first, so project packages
    resolve the built-in template by UUID). Within each subfolder the
    containers are imported sorted by filename; containers of the other kind
    and missing subfolders are skipped. Returns the imported object names,
    templates first. A missing examples directory or a non-empty database is
    a no-op and returns an empty list.
    """
    if (
        storage.list_projects()
        or storage.list_templates()
        or storage.list_folders("project")
        or storage.list_folders("template")
    ):
        return []
    if not examples_dir.is_dir():
        return []
    imported: list[str] = []
    for subdir, kind, expected in (
        (TEMPLATE_EXAMPLES_SUBDIR, "template", "template"),
        (PROJECT_EXAMPLES_SUBDIR, "project", "project"),
    ):
        folder = examples_dir / subdir
        if not folder.is_dir():
            continue
        folder_id: int | None = None
        for path in sorted(folder.glob("*.pinke")):
            package = read_container(path)
            if package.manifest.kind != expected:
                continue
            if folder_id is None:
                folder_id = storage.create_folder(EXAMPLES_FOLDER_NAME, kind=kind).id
            inspection = storage.apply_portability_import(
                package, expected_kind=expected, target_folder_id=folder_id
            )
            imported.append(inspection.object_name)
    return imported


@dataclass
class ImportInspection:
    """Read-only import action and confirmation information for the UI."""

    kind: str
    action: str
    object_uuid: str
    object_name: str
    summary: str
    requires_confirmation: bool
    template_inspection: ImportInspection | None = None


def _decimal(value: object, *, field_name: str) -> Decimal:
    """Convert a database number to a finite portable decimal."""
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise PortabilityError("invalid_decimal", field=field_name) from None
    if not result.is_finite():
        raise PortabilityError("invalid_decimal", field=field_name)
    return result


def _optional_decimal(value: object, *, field_name: str) -> Decimal | None:
    """Convert a nullable database number to a portable decimal."""
    if value is None:
        return None
    return _decimal(value, field_name=field_name)


def _identity(value: object, *, field_name: str) -> str:
    """Return a persisted identity or reject an incomplete database row."""
    if not isinstance(value, str) or not value:
        raise PortabilityError("invalid_uuid", field=field_name)
    return value


def _template_data(row: CbsTemplateRow) -> CbsTemplateData:
    """Convert one template row and only its own entries to neutral data."""
    entries = sorted(
        row.entries,
        key=lambda entry: (
            entry.position is None,
            entry.position,
            entry.code,
            entry.id,
        ),
    )
    return CbsTemplateData(
        uuid=_identity(row.uuid, field_name="template.uuid"),
        name=row.name,
        is_builtin=bool(row.is_builtin),
        entries=[
            CbsEntryData(
                key=entry.id,
                code=entry.code,
                description=entry.description or "",
                parent_key=entry.parent_id,
                position=entry.position,
                entry_type=entry.entry_type,
            )
            for entry in entries
        ],
    )


def _project_data(row: ProjectRow) -> ProjectData:
    """Convert one project aggregate without unrelated rows or folder data."""
    line_items = sorted(row.line_items, key=lambda item: item.id)
    return ProjectData(
        uuid=_identity(row.uuid, field_name="project.uuid"),
        name=row.name,
        created_at=row.created_at,
        template_uuid=row.template.uuid if row.template is not None else None,
        sponsor=row.sponsor or "",
        project_manager=row.project_manager or "",
        location=row.location or "",
        description=row.description or "",
        currency_code=row.currency_code,
        line_items=[
            LineItemData(
                key=item.id,
                description=item.description,
                notes=item.notes or "",
                quantity=_decimal(item.quantity, field_name="lineItem.quantity"),
                unit_price=_decimal(
                    item.unit_price, field_name="lineItem.unitPrice"
                ),
                cbs_code=item.cbs_code or "",
                use_unit=bool(item.use_unit),
                unit_code=item.unit_code,
                currency_code=item.currency_code,
                total_default=_optional_decimal(
                    item.total_default, field_name="lineItem.totalDefault"
                ),
                allocations=[
                    AllocationData(
                        key=allocation.id,
                        quantity=_decimal(
                            allocation.quantity, field_name="allocation.quantity"
                        ),
                        phase_key=allocation.phase_id,
                        subproject_key=allocation.subproject_id,
                    )
                    for allocation in sorted(
                        item.allocations, key=lambda allocation: allocation.id
                    )
                ],
            )
            for item in line_items
        ],
        subprojects=[
            SubprojectData(
                key=subproject.id,
                name=subproject.name,
                description=subproject.description or "",
                position=subproject.position,
            )
            for subproject in sorted(row.subprojects, key=manual_order_key)
        ],
        phases=[
            PhaseData(
                key=phase.id,
                name=phase.name,
                description=phase.description or "",
                position=phase.position,
            )
            for phase in sorted(row.phases, key=manual_order_key)
        ],
        exchange_rates=[
            ExchangeRateData(
                currency_code=rate.currency_code,
                buy_price=_decimal(rate.buy_price, field_name="exchangeRate.buyPrice"),
                sell_price=_decimal(
                    rate.sell_price, field_name="exchangeRate.sellPrice"
                ),
            )
            for rate in sorted(row.exchange_rates, key=lambda rate: rate.currency_code)
        ],
    )


def _supporting_definitions(
    storage: Storage, project: ProjectData
) -> tuple[list[CurrencyData], list[UnitData], list[str], list[str]]:
    """Load exactly the currency and unit definitions referenced by a project."""
    currency_codes = sorted(
        {
            code
            for code in [
                project.currency_code,
                *(item.currency_code for item in project.line_items),
                *(rate.currency_code for rate in project.exchange_rates),
            ]
            if code is not None
        }
    )
    unit_codes = sorted(
        {item.unit_code for item in project.line_items if item.unit_code is not None}
    )
    currency_rows = []
    if currency_codes:
        currency_rows = list(
            storage._session.execute(
                select(CurrencyRow)
                .where(CurrencyRow.code.in_(currency_codes))
                .order_by(CurrencyRow.code)
            ).scalars()
        )
    unit_rows = []
    if unit_codes:
        unit_rows = list(
            storage._session.execute(
                select(UnitRow).where(UnitRow.code.in_(unit_codes)).order_by(UnitRow.code)
            ).scalars()
        )
    if {row.code for row in currency_rows} != set(currency_codes):
        raise PortabilityError("broken_reference", field="currencies")
    if {row.code for row in unit_rows} != set(unit_codes):
        raise PortabilityError("broken_reference", field="units")
    currencies = [
        CurrencyData(
            code=row.code,
            symbol=row.symbol or "",
            symbol_position=row.symbol_position,
        )
        for row in currency_rows
    ]
    units = [UnitData(code=row.code, label=row.label or "") for row in unit_rows]
    return currencies, units, currency_codes, unit_codes


def build_project_export(
    storage: Storage, project_id: int, *, include_template: bool
) -> ExportPackageData:
    """Build a selective project package with optional assigned template."""
    storage._require_open()
    row = storage._session.get(ProjectRow, project_id)
    if row is None:
        raise PortabilityError("project_not_found", id=project_id)
    project = _project_data(row)
    template = _template_data(row.template) if include_template and row.template else None
    if include_template and template is None:
        raise PortabilityError("broken_reference", field="project.templateUuid")
    currencies, units, currency_codes, unit_codes = _supporting_definitions(
        storage, project
    )
    manifest = ManifestData(
        kind="project",
        project_uuid=project.uuid,
        template_uuid=project.template_uuid,
        template_included=template is not None,
        currency_codes=currency_codes,
        unit_codes=unit_codes,
    )
    return ExportPackageData(
        manifest=manifest,
        project=project,
        template=template,
        currencies=currencies,
        units=units,
    )


def build_template_export(storage: Storage, template_id: int) -> ExportPackageData:
    """Build a template-only package with its complete entry hierarchy."""
    storage._require_open()
    row = storage._session.get(CbsTemplateRow, template_id)
    if row is None:
        raise PortabilityError("template_not_found", id=template_id)
    template = _template_data(row)
    manifest = ManifestData(
        kind="template",
        template_uuid=template.uuid,
        template_included=True,
    )
    return ExportPackageData(manifest=manifest, template=template)


def _project_row(storage: Storage, uuid: str) -> ProjectRow | None:
    """Find a project row by persistent identity without changing it."""
    return storage._session.execute(
        select(ProjectRow).where(ProjectRow.uuid == uuid)
    ).scalars().first()


def _template_row(storage: Storage, uuid: str) -> CbsTemplateRow | None:
    """Find a template row by persistent identity without changing it."""
    return storage._session.execute(
        select(CbsTemplateRow).where(CbsTemplateRow.uuid == uuid)
    ).scalars().first()


def _builtin_additions(
    row: CbsTemplateRow, data: CbsTemplateData
) -> list[CbsEntryData]:
    """Return unambiguous user additions or reject every built-in conflict."""
    if (
        data.uuid != BUILTIN_SIA_BKP_UUID
        or not data.is_builtin
        or not row.is_builtin
        or row.uuid != BUILTIN_SIA_BKP_UUID
        or row.name != data.name
    ):
        raise PortabilityError("builtin_conflict", field="template")
    archive_by_code = {entry.code: entry for entry in data.entries}
    archive_by_key = {entry.key: entry for entry in data.entries}
    local_by_code = {entry.code: entry for entry in row.entries}
    local_by_id = {entry.id: entry for entry in row.entries}
    seed_codes = {code for code, _title, _parent in BKP_SEED_ENTRIES}
    for code, title, parent_code in BKP_SEED_ENTRIES:
        archived = archive_by_code.get(code)
        local = local_by_code.get(code)
        if archived is None or local is None:
            raise PortabilityError("builtin_conflict", field="seed", code=code)
        archived_parent = archive_by_key.get(archived.parent_key)
        local_parent = local_by_id.get(local.parent_id)
        if (
            archived.description != title
            or local.description != title
            or (archived_parent.code if archived_parent else None) != parent_code
            or (local_parent.code if local_parent else None) != parent_code
            or (
                archived.entry_type is not None
                and archived.entry_type != local.entry_type
            )
        ):
            raise PortabilityError("builtin_conflict", field="seed", code=code)
    additions: list[CbsEntryData] = []
    for entry in data.entries:
        if entry.code in seed_codes:
            continue
        local = local_by_code.get(entry.code)
        archived_parent = archive_by_key.get(entry.parent_key)
        parent_code = archived_parent.code if archived_parent else None
        if local is None:
            additions.append(entry)
            continue
        local_parent = local_by_id.get(local.parent_id)
        if (
            local.description != entry.description
            or (local_parent.code if local_parent else None) != parent_code
            or local.entry_type != entry.entry_type
        ):
            raise PortabilityError("builtin_conflict", field="userEntry", code=entry.code)
    return additions


def _validate_portable_entry_types(data: CbsTemplateData) -> None:
    """Reject invalid neutral type keys before import inspection or writes."""
    for entry in data.entries:
        try:
            require_entry_type(entry.entry_type)
        except ValidationError as error:
            raise PortabilityError(
                "invalid_schema", field="cbsEntry.type"
            ) from error


def _validate_template_target_folder(
    storage: Storage, target_folder_id: int | None
) -> int | None:
    """Validate the import target folder for a new template (kind "template")."""
    if target_folder_id is None:
        return None
    if storage._session.get(FolderRow, target_folder_id) is None:
        raise PortabilityError("folder_not_found", id=target_folder_id)
    return storage._require_folder_parent(target_folder_id, kind="template")


def _inspect_template(
    storage: Storage,
    data: CbsTemplateData,
    *,
    target_folder_id: int | None = None,
) -> ImportInspection:
    """Inspect a user or built-in template without performing any writes."""
    _validate_portable_entry_types(data)
    row = _template_row(storage, data.uuid)
    if data.is_builtin or data.uuid == BUILTIN_SIA_BKP_UUID:
        if row is None:
            # no built-in row yet: the archive installs the built-in template
            if data.uuid != BUILTIN_SIA_BKP_UUID:
                raise PortabilityError("builtin_conflict", field="template")
            _validate_template_target_folder(storage, target_folder_id)
            return ImportInspection(
                kind="template",
                action="create",
                object_uuid=data.uuid,
                object_name=data.name,
                summary=trf(
                    "Install the built-in CBS template '{name}'.", name=data.name
                ),
                requires_confirmation=False,
            )
        additions = _builtin_additions(row, data)
        if additions:
            return ImportInspection(
                kind="template",
                action="add_entries",
                object_uuid=data.uuid,
                object_name=row.name,
                summary=trf(
                    "Add {count} user entries to the built-in SIA BKP template.",
                    count=len(additions),
                ),
                requires_confirmation=True,
            )
        return ImportInspection(
            kind="template",
            action="noop",
            object_uuid=data.uuid,
            object_name=row.name,
            summary=trf("The built-in SIA BKP template is already up to date."),
            requires_confirmation=False,
        )
    name_row = storage._session.execute(
        select(CbsTemplateRow).where(CbsTemplateRow.name == data.name)
    ).scalars().first()
    if name_row is not None and (row is None or name_row.id != row.id):
        raise PortabilityError("template_name_conflict", name=data.name)
    if row is not None:
        return ImportInspection(
            kind="template",
            action="update",
            object_uuid=data.uuid,
            object_name=data.name,
            summary=trf(
                "Replace CBS template '{name}' with the imported data.", name=data.name
            ),
            requires_confirmation=True,
        )
    return ImportInspection(
        kind="template",
        action="create",
        object_uuid=data.uuid,
        object_name=data.name,
        summary=trf(
            "Import CBS template '{name}' as a new template.", name=data.name
        ),
        requires_confirmation=False,
    )


def _inspect_supporting_definitions(storage: Storage, package: ExportPackageData) -> None:
    """Reject local currency or unit definitions that differ by code."""
    for data in package.currencies:
        row = storage._session.execute(
            select(CurrencyRow).where(CurrencyRow.code == data.code)
        ).scalars().first()
        if row is not None and (
            (row.symbol or "") != data.symbol
            or row.symbol_position != data.symbol_position
        ):
            raise PortabilityError(
                "supporting_definition_conflict", kind="currency", code=data.code
            )
    for data in package.units:
        row = storage._session.execute(
            select(UnitRow).where(UnitRow.code == data.code)
        ).scalars().first()
        if row is not None and (row.label or "") != data.label:
            raise PortabilityError(
                "supporting_definition_conflict", kind="unit", code=data.code
            )


def _inspect_project(
    storage: Storage,
    package: ExportPackageData,
    *,
    target_folder_id: int | None,
) -> ImportInspection:
    """Inspect a project, its optional template, and supporting references."""
    data = package.project
    if data is None:
        raise PortabilityError("invalid_package", field="project")
    template_inspection = None
    if package.template is not None:
        if package.template.uuid != data.template_uuid:
            raise PortabilityError("identity_mismatch", field="project.templateUuid")
        template_inspection = _inspect_template(storage, package.template)
    elif data.template_uuid is not None and _template_row(
        storage, data.template_uuid
    ) is None:
        raise PortabilityError(
            "template_unavailable", uuid=data.template_uuid
        )
    _inspect_supporting_definitions(storage, package)
    row = _project_row(storage, data.uuid)
    if row is None and target_folder_id is not None:
        if storage._session.get(FolderRow, target_folder_id) is None:
            raise PortabilityError("folder_not_found", id=target_folder_id)
    if row is not None:
        summary = trf(
            "Replace project '{name}' with the imported data.", name=data.name
        )
        action = "update"
        requires_confirmation = True
    else:
        summary = trf("Import project '{name}' as a new project.", name=data.name)
        action = "create"
        requires_confirmation = False
    if template_inspection is not None:
        summary = f"{summary} {template_inspection.summary}"
        requires_confirmation = (
            requires_confirmation or template_inspection.requires_confirmation
        )
    return ImportInspection(
        kind="project",
        action=action,
        object_uuid=data.uuid,
        object_name=data.name,
        summary=summary,
        requires_confirmation=requires_confirmation,
        template_inspection=template_inspection,
    )


def inspect_import(
    storage: Storage,
    package: ExportPackageData,
    *,
    expected_kind: str | None = None,
    target_folder_id: int | None = None,
) -> ImportInspection:
    """Inspect a validated package read-only and return its required action."""
    storage._require_open()
    kind = package.manifest.kind
    if expected_kind is not None and kind != expected_kind:
        raise PortabilityError(
            "wrong_package_kind", expected=expected_kind, actual=kind
        )
    if kind == "template" and package.template is not None and package.project is None:
        return _inspect_template(
            storage, package.template, target_folder_id=target_folder_id
        )
    if kind == "project" and package.project is not None:
        return _inspect_project(storage, package, target_folder_id=target_folder_id)
    raise PortabilityError("invalid_package", field="manifest.kind")


def _replace_template_entries(
    storage: Storage, row: CbsTemplateRow, data: CbsTemplateData
) -> None:
    """Replace a user template's entries and remap every parent key."""
    for old in list(row.entries):
        storage._session.delete(old)
    storage._session.flush()
    rows_by_key: dict[int, CbsEntryRow] = {}
    for entry in data.entries:
        row_for_entry = CbsEntryRow(
            template_id=row.id,
            code=entry.code,
            description=entry.description,
            parent_id=None,
            position=entry.position,
            entry_type=entry.entry_type,
        )
        storage._session.add(row_for_entry)
        rows_by_key[entry.key] = row_for_entry
    storage._session.flush()
    for entry in data.entries:
        if entry.parent_key is not None:
            rows_by_key[entry.key].parent_id = rows_by_key[entry.parent_key].id
    storage._session.flush()


def _apply_builtin_template(
    storage: Storage,
    row: CbsTemplateRow,
    data: CbsTemplateData,
    inspection: ImportInspection,
) -> None:
    """Add only validated non-seed entries and never replace built-in seed rows."""
    if inspection.action == "noop":
        return
    additions = _builtin_additions(row, data)
    rows_by_key: dict[int, CbsEntryRow] = {}
    for entry in additions:
        row_for_entry = CbsEntryRow(
            template_id=row.id,
            code=entry.code,
            description=entry.description,
            parent_id=None,
            position=entry.position,
            entry_type=entry.entry_type,
        )
        storage._session.add(row_for_entry)
        rows_by_key[entry.key] = row_for_entry
    storage._session.flush()
    local_by_code = {
        entry.code: entry
        for entry in storage._session.execute(
            select(CbsEntryRow).where(CbsEntryRow.template_id == row.id)
        ).scalars()
    }
    archive_by_key = {entry.key: entry for entry in data.entries}
    for entry in additions:
        parent = archive_by_key.get(entry.parent_key)
        if parent is not None:
            rows_by_key[entry.key].parent_id = local_by_code[parent.code].id
    storage._session.flush()


def _apply_template(
    storage: Storage,
    data: CbsTemplateData,
    inspection: ImportInspection,
    *,
    target_folder_id: int | None = None,
) -> None:
    """Apply one inspected template while preserving its logical identity."""
    row = _template_row(storage, data.uuid)
    if data.is_builtin or data.uuid == BUILTIN_SIA_BKP_UUID:
        if row is None:
            # install the built-in template from the archive
            if data.uuid != BUILTIN_SIA_BKP_UUID:
                raise PortabilityError("builtin_conflict", field="template")
            folder_id = _validate_template_target_folder(storage, target_folder_id)
            row = CbsTemplateRow(
                name=data.name,
                is_builtin=True,
                uuid=BUILTIN_SIA_BKP_UUID,
                description=BUILTIN_TEMPLATE_DESCRIPTION,
                folder_id=folder_id,
                position=storage._append_position(
                    CbsTemplateRow, CbsTemplateRow.folder_id, folder_id
                ),
            )
            storage._session.add(row)
            storage._session.flush()
            _replace_template_entries(storage, row, data)
            return
        _apply_builtin_template(storage, row, data, inspection)
        return
    if inspection.action == "create":
        folder_id = _validate_template_target_folder(storage, target_folder_id)
        row = CbsTemplateRow(
            name=data.name,
            is_builtin=False,
            uuid=data.uuid,
            folder_id=folder_id,
            position=storage._append_position(
                CbsTemplateRow, CbsTemplateRow.folder_id, folder_id
            ),
        )
        storage._session.add(row)
        storage._session.flush()
    elif row is None:
        raise PortabilityError("template_not_found", uuid=data.uuid)
    else:
        row.name = data.name
    _replace_template_entries(storage, row, data)


def apply_import(
    storage: Storage,
    package: ExportPackageData,
    *,
    expected_kind: str | None = None,
    target_folder_id: int | None = None,
) -> ImportInspection:
    """Repeat inspection and apply one package in a single atomic transaction."""
    storage._require_open()
    try:
        inspection = inspect_import(
            storage,
            package,
            expected_kind=expected_kind,
            target_folder_id=target_folder_id,
        )
        if package.manifest.kind == "template" and package.template is not None:
            _apply_template(
                storage,
                package.template,
                inspection,
                target_folder_id=target_folder_id,
            )
        elif package.manifest.kind == "project" and package.project is not None:
            _apply_project(
                storage,
                package,
                inspection,
                target_folder_id=target_folder_id,
            )
        else:
            raise PortabilityError("invalid_package", field="manifest.kind")
        storage._session.commit()
        return inspection
    except IntegrityError as error:
        storage._session.rollback()
        raise PortabilityError("import_constraint_failed") from error
    except Exception:
        storage._session.rollback()
        raise


def _apply_supporting_definitions(storage: Storage, package: ExportPackageData) -> None:
    """Create only missing supporting rows; identical local rows remain no-ops."""
    for data in package.currencies:
        row = storage._session.execute(
            select(CurrencyRow).where(CurrencyRow.code == data.code)
        ).scalars().first()
        if row is None:
            storage._session.add(
                CurrencyRow(
                    code=data.code,
                    symbol=data.symbol,
                    symbol_position=data.symbol_position,
                )
            )
    for data in package.units:
        row = storage._session.execute(
            select(UnitRow).where(UnitRow.code == data.code)
        ).scalars().first()
        if row is None:
            storage._session.add(UnitRow(code=data.code, label=data.label))
    storage._session.flush()


def _clear_project_children(storage: Storage, row: ProjectRow) -> None:
    """Delete only the owned children of one project in foreign-key order."""
    for item in list(row.line_items):
        for allocation in list(item.allocations):
            storage._session.delete(allocation)
        storage._session.delete(item)
    for collection in (row.exchange_rates, row.subprojects, row.phases):
        for child in list(collection):
            storage._session.delete(child)
    storage._session.flush()


def _apply_project(
    storage: Storage,
    package: ExportPackageData,
    inspection: ImportInspection,
    *,
    target_folder_id: int | None,
) -> None:
    """Apply a complete project aggregate in dependency order with ID maps."""
    data = package.project
    if data is None:
        raise PortabilityError("invalid_package", field="project")
    if package.template is not None:
        if inspection.template_inspection is None:
            raise PortabilityError("invalid_package", field="templateInspection")
        _apply_template(storage, package.template, inspection.template_inspection)
    _apply_supporting_definitions(storage, package)
    template_row = (
        _template_row(storage, data.template_uuid)
        if data.template_uuid is not None
        else None
    )
    if data.template_uuid is not None and template_row is None:
        raise PortabilityError("template_unavailable", uuid=data.template_uuid)
    row = _project_row(storage, data.uuid)
    if inspection.action == "create":
        row = ProjectRow(
            name=data.name,
            created_at=data.created_at,
            cbs_template_id=template_row.id if template_row else None,
            sponsor=data.sponsor,
            project_manager=data.project_manager,
            location=data.location,
            description=data.description,
            folder_id=target_folder_id,
            position=storage._append_position(
                ProjectRow, ProjectRow.folder_id, target_folder_id
            ),
            currency_code=data.currency_code,
            uuid=data.uuid,
        )
        storage._session.add(row)
        storage._session.flush()
    elif row is None:
        raise PortabilityError("project_not_found", uuid=data.uuid)
    else:
        _clear_project_children(storage, row)
        row.name = data.name
        row.created_at = data.created_at
        row.cbs_template_id = template_row.id if template_row else None
        row.sponsor = data.sponsor
        row.project_manager = data.project_manager
        row.location = data.location
        row.description = data.description
        row.currency_code = data.currency_code
    subproject_ids: dict[int, int] = {}
    for subproject in data.subprojects:
        child = SubprojectRow(
            project_id=row.id,
            name=subproject.name,
            description=subproject.description,
            position=subproject.position,
        )
        storage._session.add(child)
        storage._session.flush()
        subproject_ids[subproject.key] = child.id
    phase_ids: dict[int, int] = {}
    for phase in data.phases:
        child = PhaseRow(
            project_id=row.id,
            name=phase.name,
            description=phase.description,
            position=phase.position,
        )
        storage._session.add(child)
        storage._session.flush()
        phase_ids[phase.key] = child.id
    for rate in data.exchange_rates:
        storage._session.add(
            ExchangeRateRow(
                project_id=row.id,
                currency_code=rate.currency_code,
                buy_price=float(rate.buy_price),
                sell_price=float(rate.sell_price),
            )
        )
    item_ids: dict[int, int] = {}
    for item in data.line_items:
        child = LineItemRow(
            project_id=row.id,
            description=item.description,
            notes=item.notes,
            quantity=float(item.quantity),
            unit_price=float(item.unit_price),
            cbs_code=item.cbs_code,
            use_unit=item.use_unit,
            unit_code=item.unit_code,
            currency_code=item.currency_code,
            total_default=(
                float(item.total_default) if item.total_default is not None else None
            ),
        )
        storage._session.add(child)
        storage._session.flush()
        item_ids[item.key] = child.id
    for item in data.line_items:
        for allocation in item.allocations:
            storage._session.add(
                LineItemAllocationRow(
                    line_item_id=item_ids[item.key],
                    phase_id=(
                        phase_ids[allocation.phase_key]
                        if allocation.phase_key is not None
                        else None
                    ),
                    subproject_id=(
                        subproject_ids[allocation.subproject_key]
                        if allocation.subproject_key is not None
                        else None
                    ),
                    quantity=float(allocation.quantity),
                )
            )
    storage._session.flush()
