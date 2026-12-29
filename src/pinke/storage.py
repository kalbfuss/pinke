"""SQLite-backed storage for pinke, accessed exclusively via SQLAlchemy."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    Boolean,
    Column,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
    func,
    inspect,
    select,
    text,
    true,
)
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.exc import IntegrityError, ResourceClosedError
from sqlalchemy.orm import Session, configure_mappers, declarative_base, relationship
from sqlalchemy_history import make_versioned

from pinke.bkp_seed import BKP_SEED_ENTRIES, bkp_entry_type
from pinke.cbs import (
    BUILTIN_SIA_BKP_UUID,
    BUILTIN_TEMPLATE_DESCRIPTION,
    DEFAULT_TEMPLATE_NAME,
    CbsEntry,
    CbsTemplate,
    sort_entries_tree,
)
from pinke.i18n import tr, trf
from pinke.models import (
    Currency,
    ExchangeRate,
    Folder,
    LineItem,
    LineItemAllocation,
    Phase,
    Project,
    Subproject,
    Unit,
    PREFIX,
    SUFFIX,
    convert_to_default,
    generate_uuid4,
    manual_order_key,
)
from pinke.models import project_total as compute_total
from pinke.validation import (
    ValidationError,
    require_cbs_code,
    require_currency_code,
    require_entry_code,
    require_entry_parent,
    require_entry_type,
    require_non_empty,
    require_positive_quantity,
    require_positive_rate,
    require_price,
    require_symbol_position,
    require_template_name,
    require_unique_allocation_keys,
    require_unit_code,
)

# Versioning must be activated before the row classes below are defined:
# sqlalchemy-history collects versioned classes via mapper instrumentation
# events and builds their history models when mappers are configured.
# user_cls=None: pinke has no user model for the transaction table.
# strategy="subquery": the validity strategy maintains end_transaction_id
# with a subquery per version row, which is quadratic for the 917-entry
# built-in seed load; the subquery strategy appends one history row per
# change without per-row maintenance.
make_versioned(user_cls=None, options={"strategy": "subquery"})

Base = declarative_base()

DatabaseState = dict[str, dict[int, dict[str, object]]]
"""Snapshot of all data tables: table name -> row id -> column values."""

_ENTRY_TYPE_UNSET = object()
"""Distinguish an omitted entry-type update from an explicit unassigned value."""

DEFAULT_CURRENCY_CODE = "CHF"
"""Currency code new and backfilled projects default to when available."""

SEED_CURRENCIES: list[tuple[str, str, str]] = [
    ("CHF", "", SUFFIX),
    ("EUR", "€", SUFFIX),
    ("USD", "$", PREFIX),
]
"""Currencies seeded into an empty currencies table: (code, symbol, position)."""

SEED_UNITS: list[tuple[str, str]] = [
    ("h", "Work hours"),
    ("pc", "Pieces"),
    ("m3", "Volume"),
    ("m2", "Area"),
    ("m", "Length"),
    ("kg", "Mass"),
]
"""Units of measure seeded into an empty units table: (code, label).

The labels are English source texts; they are translated via ``tr()`` at
display time (see ``i18n._declare_variable_msgids``).
"""


PROJECT_UUID_INDEX = Index("uq_projects_uuid", "uuid", unique=True)
"""Unique identity index for current project rows."""
CBS_TEMPLATE_UUID_INDEX = Index("uq_cbs_templates_uuid", "uuid", unique=True)
"""Unique identity index for current CBS template rows."""
CBS_BUILTIN_SINGLETON_INDEX = Index(
    "uq_cbs_templates_builtin_singleton",
    "is_builtin",
    unique=True,
    sqlite_where=text("is_builtin = 1"),
)
"""Partial unique index permitting at most one built-in CBS template."""
UUID_INDEXES = (
    PROJECT_UUID_INDEX,
    CBS_TEMPLATE_UUID_INDEX,
    CBS_BUILTIN_SINGLETON_INDEX,
)
"""Identity indexes created after backfilling legacy databases."""


def _utcnow_iso() -> str:
    """The current UTC time as an ISO-8601 string (the stored timestamp format)."""
    return datetime.now(timezone.utc).isoformat()


def _parse_timestamp(value: str | None) -> datetime | None:
    """Parse a stored timestamp into a timezone-aware UTC datetime.

    Naive values (legacy rows written by SQLite's ``datetime('now')``) are
    assumed to be UTC already.
    """
    if not value:
        return None
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


class ProjectRow(Base):
    """ORM row for the projects table."""

    __versioned__ = {}
    __tablename__ = "projects"
    __table_args__ = (PROJECT_UUID_INDEX,)
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    created_at = Column(String, nullable=False, default=_utcnow_iso)
    last_modified = Column(String, nullable=True, default=_utcnow_iso)
    """ISO-8601 UTC of the last change to the project or its line items.

    Nullable only so older databases can add the column via ALTER TABLE; new
    rows always get a value from the Python-side default, and a startup
    backfill fills legacy rows with ``created_at``.
    """
    cbs_template_id = Column(Integer, ForeignKey("cbs_templates.id"), nullable=True)
    sponsor = Column(String, nullable=False, server_default="", default="")
    project_manager = Column(String, nullable=False, server_default="", default="")
    location = Column(String, nullable=False, server_default="", default="")
    description = Column(String, nullable=False, server_default="", default="")
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=True)
    position = Column(Integer, nullable=True)
    currency_code = Column(String(3), nullable=True)
    uuid = Column(String(36), nullable=True, default=generate_uuid4)
    line_items = relationship(
        "LineItemRow", cascade="all, delete-orphan", back_populates="project"
    )
    exchange_rates = relationship(
        "ExchangeRateRow", cascade="all, delete-orphan", back_populates="project"
    )
    subprojects = relationship(
        "SubprojectRow", cascade="all, delete-orphan", back_populates="project"
    )
    phases = relationship(
        "PhaseRow", cascade="all, delete-orphan", back_populates="project"
    )
    template = relationship("CbsTemplateRow")


class FolderRow(Base):
    """ORM row for the folders table: a group in an overview tree.

    ``parent_id`` references another folder (the parent in the hierarchy);
    NULL marks a top-level folder. ``kind`` scopes the hierarchy:
    "project" folders group projects in the project overview, "template"
    folders group CBS templates in the CBS overview — the two never mix.
    """

    __versioned__ = {}
    __tablename__ = "folders"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False, server_default="", default="")
    parent_id = Column(Integer, ForeignKey("folders.id"), nullable=True)
    position = Column(Integer, nullable=True)
    kind = Column(String, nullable=False, server_default="project", default="project")


class CurrencyRow(Base):
    """ORM row for the currencies table: a configurable currency.

    ``code`` is the unique 3-letter code projects reference via
    ``ProjectRow.currency_code``; ``symbol`` may be empty (amounts then show
    the code); ``symbol_position`` is "prefix" or "suffix".
    """

    __versioned__ = {}
    __tablename__ = "currencies"
    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(3), nullable=False, unique=True)
    symbol = Column(String, nullable=False, server_default="", default="")
    symbol_position = Column(String, nullable=False, server_default=SUFFIX, default=SUFFIX)


class UnitRow(Base):
    """ORM row for the units table: a configurable unit of measure.

    ``code`` is the unique short symbol line items reference via
    ``LineItemRow.unit_code`` ("h", "pc"); ``label`` is the optional long
    name ("Work hours"), an English source text for the seed units.
    """

    __versioned__ = {}
    __tablename__ = "units"
    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(16), nullable=False, unique=True)
    label = Column(String, nullable=False, server_default="", default="")


class LineItemRow(Base):
    """ORM row for the line_items table.

    ``currency_code`` is the line item's currency (NULL = the project's
    primary currency, backfilled on migration); ``total_default`` is the
    stored line total converted into the project's primary currency;
    ``notes`` is the free-text notes of the line item (empty default);
    ``unit_code`` is the line item's unit of measure (NULL = no unit);
    ``use_unit`` says whether quantity x unit_price applies (true) or the
    quantities are direct costs in the item's currency (false) — the
    server default backfills existing rows to true on migration.
    """

    __versioned__ = {}
    __tablename__ = "line_items"
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    description = Column(String, nullable=False)
    notes = Column(String, nullable=False, server_default="", default="")
    quantity = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=False)
    cbs_code = Column(String, nullable=False, server_default="", default="")
    use_unit = Column(Boolean, nullable=False, server_default=true(), default=True)
    unit_code = Column(String(16), nullable=True)
    currency_code = Column(String(3), nullable=True)
    total_default = Column(Float, nullable=True)
    project = relationship("ProjectRow", back_populates="line_items")
    allocations = relationship(
        "LineItemAllocationRow", cascade="all, delete-orphan", back_populates="line_item"
    )


class LineItemAllocationRow(Base):
    """ORM row for the line_item_allocations table: one phase/subproject allocation.

    ``line_item_id`` references the owning line item (cascade delete);
    ``phase_id`` / ``subproject_id`` reference the project's phase / subproject
    (NULL = unassigned). The (line_item_id, phase_id, subproject_id)
    combination is unique per line item (enforced in code, since SQL UNIQUE
    treats NULLs as distinct).
    """

    __versioned__ = {}
    __tablename__ = "line_item_allocations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    line_item_id = Column(
        Integer, ForeignKey("line_items.id", ondelete="CASCADE"), nullable=False
    )
    phase_id = Column(Integer, ForeignKey("project_phases.id", ondelete="CASCADE"), nullable=True)
    subproject_id = Column(
        Integer, ForeignKey("subprojects.id", ondelete="CASCADE"), nullable=True
    )
    quantity = Column(Float, nullable=False)
    line_item = relationship("LineItemRow", back_populates="allocations")


class ExchangeRateRow(Base):
    """ORM row for the exchange_rates table: one used foreign currency per project.

    ``buy_price`` / ``sell_price`` are the price of 1 unit of
    ``currency_code`` in the project's primary currency when buying (applied to
    costs) / selling (applied to credits). Unique per (project, currency).
    """

    __versioned__ = {}
    __tablename__ = "exchange_rates"
    __table_args__ = (UniqueConstraint("project_id", "currency_code"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    currency_code = Column(String(3), nullable=False)
    buy_price = Column(Float, nullable=False)
    sell_price = Column(Float, nullable=False)
    project = relationship("ProjectRow", back_populates="exchange_rates")


class SubprojectRow(Base):
    """ORM row for the subprojects table: a subproject of a project.

    ``project_id`` references the owning project (deleted with it via the
    cascade); ``name`` is required, ``description`` optional free text;
    ``position`` is the manual order within the project (dense 0-based,
    auto-assigned, backfilled on migration).
    """

    __versioned__ = {}
    __tablename__ = "subprojects"
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    name = Column(String, nullable=False)
    description = Column(String, nullable=False, server_default="", default="")
    position = Column(Integer, nullable=True)
    project = relationship("ProjectRow", back_populates="subprojects")


class PhaseRow(Base):
    """ORM row for the project_phases table: a project phase of a project.

    ``project_id`` references the owning project (deleted with it via the
    cascade); ``name`` is required, ``description`` optional free text;
    ``position`` is the manual order within the project (dense 0-based,
    auto-assigned, backfilled on migration).
    """

    __versioned__ = {}
    __tablename__ = "project_phases"
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    name = Column(String, nullable=False)
    description = Column(String, nullable=False, server_default="", default="")
    position = Column(Integer, nullable=True)
    project = relationship("ProjectRow", back_populates="phases")


class CbsTemplateRow(Base):
    """ORM row for the cbs_templates table."""

    __versioned__ = {}
    __tablename__ = "cbs_templates"
    __table_args__ = (CBS_TEMPLATE_UUID_INDEX, CBS_BUILTIN_SINGLETON_INDEX)
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)
    is_builtin = Column(Boolean, nullable=False, default=False)
    uuid = Column(String(36), nullable=True, default=generate_uuid4)
    created_at = Column(String, nullable=True, default=_utcnow_iso)
    last_modified = Column(String, nullable=True, default=_utcnow_iso)
    """ISO-8601 UTC timestamps; nullable only for ALTER TABLE on old
    databases — new rows always get values, legacy rows are backfilled on
    startup. ``last_modified`` also bumps on entry changes."""
    description = Column(String, nullable=False, server_default="", default="")
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=True)
    position = Column(Integer, nullable=True)
    entries = relationship(
        "CbsEntryRow", cascade="all, delete-orphan", back_populates="template"
    )


class CbsEntryRow(Base):
    """ORM row for the cbs_entries table: one position of a CBS template.

    ``parent_id`` references another entry of the same template (the parent
    position in the hierarchy); NULL marks a top-level entry. ``entry_type``
    stores an optional stable cost-type key and is included in version history.
    """

    __versioned__ = {}
    __tablename__ = "cbs_entries"
    __table_args__ = (UniqueConstraint("template_id", "code"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    template_id = Column(
        Integer, ForeignKey("cbs_templates.id", ondelete="CASCADE"), nullable=False
    )
    code = Column(String, nullable=False)
    description = Column(String, nullable=False, server_default="", default="")
    parent_id = Column(Integer, ForeignKey("cbs_entries.id"), nullable=True)
    position = Column(Integer, nullable=True)
    entry_type = Column(String, nullable=True)
    template = relationship("CbsTemplateRow", back_populates="entries")


DATA_ROW_CLASSES = (
    ProjectRow,
    LineItemRow,
    LineItemAllocationRow,
    ExchangeRateRow,
    SubprojectRow,
    PhaseRow,
    CbsTemplateRow,
    CbsEntryRow,
    FolderRow,
    CurrencyRow,
    UnitRow,
)
"""All versioned data row classes, in snapshot order (read order is irrelevant)."""

DELETE_ORDER = (LineItemAllocationRow, LineItemRow, ExchangeRateRow, SubprojectRow, PhaseRow, CbsEntryRow, ProjectRow, FolderRow, CbsTemplateRow, CurrencyRow, UnitRow)
"""Restore deletion order: children before parents so foreign keys hold."""

INSERT_ORDER = (CbsTemplateRow, CbsEntryRow, FolderRow, CurrencyRow, UnitRow, ProjectRow, ExchangeRateRow, LineItemRow, SubprojectRow, PhaseRow, LineItemAllocationRow)
"""Restore insertion order: parents before children so foreign keys hold."""

UPDATE_ORDER = (CurrencyRow, UnitRow, ProjectRow, ExchangeRateRow, LineItemRow, LineItemAllocationRow, SubprojectRow, PhaseRow, FolderRow, CbsTemplateRow, CbsEntryRow)
"""Restore update order (all data classes; kept explicit for symmetry)."""


def _validate_uuid_values(
    rows: list[tuple[int, object]], table_name: str, *, allow_missing: bool
) -> None:
    """Validate canonical, distinct UUIDv4 values for one entity table.

    Missing values are accepted only for startup backfill. Snapshot restores
    require every value so they never generate a replacement identity.
    """
    seen: dict[str, int] = {}
    for row_id, value in rows:
        if not value:
            if allow_missing:
                continue
            raise ValueError(f"{table_name} row {row_id} has no UUID")
        if not isinstance(value, str):
            raise ValueError(f"{table_name} row {row_id} has an invalid UUIDv4")
        try:
            parsed = uuid.UUID(value)
        except (ValueError, TypeError, AttributeError):
            raise ValueError(
                f"{table_name} row {row_id} has an invalid UUIDv4: {value!r}"
            ) from None
        if (
            parsed.version != 4
            or parsed.variant != uuid.RFC_4122
            or str(parsed) != value
        ):
            raise ValueError(
                f"{table_name} row {row_id} has a non-canonical UUIDv4: {value!r}"
            )
        if value in seen:
            raise ValueError(
                f"{table_name} rows {seen[value]} and {row_id} share UUID {value}"
            )
        seen[value] = row_id


def _validate_builtin_uuid_identities(
    rows: list[tuple[int, object, bool]],
) -> None:
    """Validate the built-in singleton and its reserved permanent identity."""
    if sum(1 for _row_id, _value, is_builtin in rows if is_builtin) > 1:
        raise ValueError("cbs_templates contains multiple built-in rows")
    for row_id, value, is_builtin in rows:
        if is_builtin and value and value != BUILTIN_SIA_BKP_UUID:
            raise ValueError(
                "built-in SIA BKP template UUID conflict: "
                f"expected {BUILTIN_SIA_BKP_UUID}, found {value!r}"
            )
        if not is_builtin and value == BUILTIN_SIA_BKP_UUID:
            raise ValueError(
                f"cbs_templates row {row_id} uses the reserved built-in UUID"
            )


class Storage:
    """CRUD access to the pinke SQLite database, exclusively via SQLAlchemy."""

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self._engine = create_engine(f"sqlite:///{self.path}")
        # Configure mappers first: sqlalchemy-history builds the history
        # models into Base.metadata only at mapper configuration time, and
        # create_all must see them to create the history tables.
        configure_mappers()
        Base.metadata.create_all(self._engine, checkfirst=True)
        self._migrate()
        self._session = Session(self._engine)
        self._closed = False
        self._preflight_uuid_identities()
        self._backfill_uuid_identities()
        self._create_uuid_indexes()
        self._sync_builtin_template()
        self._backfill_project_templates()
        self._backfill_positions()
        self._backfill_item_positions()
        self._backfill_subproject_positions()
        self._backfill_phase_positions()
        self._backfill_timestamps()
        self._seed_currencies()
        self._backfill_project_currencies()
        self._backfill_item_currencies()
        self._seed_units()

    def _backfill_timestamps(self) -> None:
        """Fill missing Created/Last-modified values on legacy rows.

        Runs on every startup but only touches rows with a NULL timestamp:
        projects get ``last_modified = created_at`` (their creation time is
        known), templates get both fields from each other or from now when
        neither is known. New rows always carry values from the column
        defaults, so user data is never overwritten.
        """
        changed = False
        for row in self._session.execute(select(ProjectRow)).scalars():
            if row.last_modified is None:
                row.last_modified = row.created_at or _utcnow_iso()
                changed = True
        for row in self._session.execute(select(CbsTemplateRow)).scalars():
            if row.created_at is None and row.last_modified is None:
                row.created_at = row.last_modified = _utcnow_iso()
                changed = True
            elif row.created_at is None:
                row.created_at = row.last_modified
                changed = True
            elif row.last_modified is None:
                row.last_modified = row.created_at
                changed = True
        if changed:
            self._session.commit()

    def _touch(self, row) -> None:
        """Set a row's ``last_modified`` to now (in place, before the commit)."""
        row.last_modified = _utcnow_iso()

    def _backfill_subproject_positions(self) -> None:
        """Assign dense positions to subprojects that have none, in creation order.

        Runs on every startup but only touches rows with a NULL position, so
        a user-reordered list keeps its order.
        """
        changed = False
        rows = self._session.execute(select(SubprojectRow)).scalars()
        groups: dict[int, list] = {}
        for row in rows:
            groups.setdefault(row.project_id, []).append(row)
        for group in groups.values():
            if all(row.position is not None for row in group):
                continue
            next_pos = max(
                (row.position for row in group if row.position is not None),
                default=-1,
            ) + 1
            for row in sorted(group, key=lambda r: r.id):  # creation order
                if row.position is None:
                    row.position = next_pos
                    next_pos += 1
                    changed = True
        if changed:
            self._session.commit()

    def _backfill_phase_positions(self) -> None:
        """Assign dense positions to phases that have none, in creation order.

        Runs on every startup but only touches rows with a NULL position, so
        a user-reordered list keeps its order.
        """
        changed = False
        rows = self._session.execute(select(PhaseRow)).scalars()
        groups: dict[int, list] = {}
        for row in rows:
            groups.setdefault(row.project_id, []).append(row)
        for group in groups.values():
            if all(row.position is not None for row in group):
                continue
            next_pos = max(
                (row.position for row in group if row.position is not None),
                default=-1,
            ) + 1
            for row in sorted(group, key=lambda r: r.id):  # creation order
                if row.position is None:
                    row.position = next_pos
                    next_pos += 1
                    changed = True
        if changed:
            self._session.commit()

    def _seed_currencies(self) -> None:
        """Fill an empty currencies table with the built-in seed currencies."""
        if self._session.execute(select(func.count(CurrencyRow.id))).scalar_one():
            return
        for code, symbol, position in SEED_CURRENCIES:
            self._session.add(
                CurrencyRow(code=code, symbol=symbol, symbol_position=position)
            )
        self._session.commit()

    def _seed_units(self) -> None:
        """Fill an empty units table with the built-in seed units of measure."""
        if self._session.execute(select(func.count(UnitRow.id))).scalar_one():
            return
        for code, label in SEED_UNITS:
            self._session.add(UnitRow(code=code, label=label))
        self._session.commit()

    def default_currency_code(self) -> str | None:
        """The currency code new and backfilled projects default to.

        CHF when it exists, else the first currency by code, else None when
        no currency is configured at all.
        """
        if (
            self._session.execute(
                select(CurrencyRow).where(CurrencyRow.code == DEFAULT_CURRENCY_CODE)
            ).scalars().first()
            is not None
        ):
            return DEFAULT_CURRENCY_CODE
        row = self._session.execute(
            select(CurrencyRow).order_by(CurrencyRow.code)
        ).scalars().first()
        return row.code if row is not None else None

    def _backfill_project_currencies(self) -> None:
        """Assign the default currency to projects that have none."""
        default = self.default_currency_code()
        if default is None:
            return
        rows = self._session.execute(
            select(ProjectRow).where(ProjectRow.currency_code.is_(None))
        ).scalars()
        changed = False
        for row in rows:
            row.currency_code = default
            changed = True
        if changed:
            self._session.commit()

    def _backfill_item_currencies(self) -> None:
        """Give existing line items the project's currency and the raw total.

        Rows from before the currency columns existed get ``currency_code`` =
        the project's primary currency and ``total_default`` =
        quantity x unit_price (the implicit rate 1 of the primary currency).
        """
        changed = False
        rows = self._session.execute(select(LineItemRow)).scalars()
        for row in rows:
            if row.currency_code is None:
                project = self._session.get(ProjectRow, row.project_id)
                row.currency_code = project.currency_code if project else None
                changed = True
            if row.total_default is None:
                row.total_default = row.quantity * row.unit_price
                changed = True
        if changed:
            self._session.commit()

    def _migrate(self) -> None:
        """Add columns missing from older database versions (additive, via Alembic ops)."""
        inspector = inspect(self._engine)
        with self._engine.begin() as conn:
            op = Operations(MigrationContext.configure(conn))
            for table in Base.metadata.tables.values():
                if not inspector.has_table(table.name):
                    continue
                existing = {col["name"] for col in inspector.get_columns(table.name)}
                for column in table.c:
                    if column.name not in existing:
                        op.add_column(table.name, column)

    def _preflight_uuid_identities(self) -> None:
        """Validate current-row identities before any UUID backfill write.

        Invalid or non-canonical UUIDs, duplicates within an entity table,
        multiple built-in rows, and conflicts with the reserved built-in
        identity raise ``ValueError`` without changing any identity.
        """
        projects = self._session.execute(select(ProjectRow)).scalars().all()
        templates = self._session.execute(select(CbsTemplateRow)).scalars().all()
        _validate_uuid_values(
            [(row.id, row.uuid) for row in projects],
            "projects",
            allow_missing=True,
        )
        _validate_uuid_values(
            [(row.id, row.uuid) for row in templates],
            "cbs_templates",
            allow_missing=True,
        )
        _validate_builtin_uuid_identities(
            [(row.id, row.uuid, bool(row.is_builtin)) for row in templates]
        )

    def _backfill_uuid_identities(self) -> None:
        """Fill missing current-row UUIDs and commit before index creation.

        Projects and user templates receive random UUIDv4 values. A built-in
        SIA BKP row receives its permanent cross-installation constant.
        Existing nonempty values were validated by preflight and are untouched.
        """
        projects = self._session.execute(select(ProjectRow)).scalars()
        for row in projects:
            if not row.uuid:
                row.uuid = generate_uuid4()
        templates = self._session.execute(select(CbsTemplateRow)).scalars()
        for row in templates:
            if not row.uuid:
                row.uuid = (
                    BUILTIN_SIA_BKP_UUID if row.is_builtin else generate_uuid4()
                )
        self._session.commit()

    def _create_uuid_indexes(self) -> None:
        """Create missing identity indexes after the backfill has committed.

        ``checkfirst=True`` makes this safe on fresh databases and allows a
        restart to retry only indexes missing after an interrupted migration.
        """
        for index in UUID_INDEXES:
            index.create(self._engine, checkfirst=True)

    def _sync_builtin_template(self) -> None:
        """Synchronize the built-in template with the bundled BKP seed.

        Creates the built-in SIA BKP template when missing with its permanent
        UUID, rejects a conflicting identity, inserts seed entries whose code
        is not yet present, refreshes the official title and parent link of
        seed entries, fills only missing seed types, and preserves explicit
        seed choices and user-added entries. Parent links are set in a second
        pass once all rows have ids.
        Writes happen only when something actually changed, so opening an
        up-to-date database stays read-only (no version-history rows).
        """
        row = self._session.execute(
            select(CbsTemplateRow).where(CbsTemplateRow.is_builtin.is_(True))
        ).scalar_one_or_none()
        changed = False
        if row is None:
            row = CbsTemplateRow(
                name=DEFAULT_TEMPLATE_NAME,
                is_builtin=True,
                uuid=BUILTIN_SIA_BKP_UUID,
                description=BUILTIN_TEMPLATE_DESCRIPTION,
            )
            self._session.add(row)
            self._session.flush()
            changed = True
        elif not row.description:
            row.description = BUILTIN_TEMPLATE_DESCRIPTION
            changed = True
        elif row.uuid != BUILTIN_SIA_BKP_UUID:
            raise ValueError(
                "built-in SIA BKP template UUID conflict: "
                f"expected {BUILTIN_SIA_BKP_UUID}, found {row.uuid!r}"
            )
        existing = {entry.code: entry for entry in row.entries}
        for code, title, _parent_code in BKP_SEED_ENTRIES:
            entry = existing.get(code)
            if entry is None:
                entry = CbsEntryRow(
                    template_id=row.id,
                    code=code,
                    description=title,
                    entry_type=bkp_entry_type(code),
                )
                self._session.add(entry)
                existing[code] = entry
                changed = True
            elif entry.description != title:
                entry.description = title
                changed = True
            if entry.entry_type is None:
                entry.entry_type = bkp_entry_type(code)
                changed = True
        if changed:
            self._session.flush()
        for code, _title, parent_code in BKP_SEED_ENTRIES:
            if parent_code is None:
                continue
            entry = existing.get(code)
            parent = existing.get(parent_code)
            if entry is not None and parent is not None and entry.parent_id != parent.id:
                entry.parent_id = parent.id
                changed = True
        if changed:
            self._session.commit()

    def _backfill_project_templates(self) -> None:
        """Point projects without a CBS template at the built-in template."""
        builtin_id = self._builtin_template_id()
        rows = self._session.execute(
            select(ProjectRow).where(ProjectRow.cbs_template_id.is_(None))
        ).scalars()
        for row in rows:
            row.cbs_template_id = builtin_id
        self._session.commit()

    def _next_position(self, template_id: int) -> int:
        """Next free position at the end of a template's entry order."""
        current = self._session.execute(
            select(func.max(CbsEntryRow.position)).where(
                CbsEntryRow.template_id == template_id
            )
        ).scalar_one_or_none()
        return (current if current is not None else -1) + 1

    def _backfill_positions(self) -> None:
        """Assign positions to entries that have none, keeping the current order.

        Entries without a position sort after the positioned ones (by code), so
        backfilling appends them in code order after the current maximum. Runs
        on every startup but only touches rows with a NULL position, so user
        reordering is preserved.
        """
        changed = False
        for template in self._session.execute(select(CbsTemplateRow)).scalars():
            missing = self._session.execute(
                select(func.count(CbsEntryRow.id))
                .where(CbsEntryRow.template_id == template.id)
                .where(CbsEntryRow.position.is_(None))
            ).scalar_one()
            if not missing:
                continue
            entries = [self._to_entry(e) for e in template.entries]
            next_pos = max(
                (e.position for e in entries if e.position is not None), default=-1
            ) + 1
            for entry in sort_entries_tree(entries):
                if entry.position is None:
                    self._session.get(CbsEntryRow, entry.id).position = next_pos
                    next_pos += 1
                    changed = True
        if changed:
            self._session.commit()

    def _renumber_positions(self, template_id: int) -> None:
        """Assign dense positions 0..n-1 in tree order after a structural change.

        The queried row objects are updated directly — going through
        ``session.get`` per row would trigger an autoflush per row and
        freeze the UI on large templates.
        """
        rows = list(
            self._session.execute(
                select(CbsEntryRow).where(CbsEntryRow.template_id == template_id)
            ).scalars()
        )
        by_id = {row.id: row for row in rows}
        entries = [self._to_entry(row) for row in rows]
        for position, entry in enumerate(sort_entries_tree(entries)):
            by_id[entry.id].position = position

    def _backfill_item_positions(self) -> None:
        """Assign dense manual-order positions where groups have NULL positions.

        Groups are renumbered in (position, name, id) order, so existing
        databases keep their name order and rows without a position append
        at the end. Runs on every startup but only touches incomplete
        groups, so the user's manual order is preserved.
        """
        changed = False
        for row_cls, parent_attr in (
            (FolderRow, "parent_id"),
            (ProjectRow, "folder_id"),
            (CbsTemplateRow, "folder_id"),
        ):
            parent_column = getattr(row_cls, parent_attr)
            groups: dict[int | None, list] = {}
            for row in self._session.execute(select(row_cls)).scalars():
                groups.setdefault(getattr(row, parent_attr), []).append(row)
            for group in groups.values():
                if all(row.position is not None for row in group):
                    continue
                group.sort(key=manual_order_key)
                for position, row in enumerate(group):
                    if row.position != position:
                        row.position = position
                        changed = True
        if changed:
            self._session.commit()

    def _manual_siblings(self, row_cls, parent_column, parent_id, exclude_id=None, kind=None) -> list:
        """The rows of a group in manual order (position, name, id).

        ``kind`` scopes folder groups: only folders of the same kind share
        a parent group (project and template folders never mix).
        """
        query = select(row_cls).where(parent_column == parent_id)
        if kind is not None:
            query = query.where(row_cls.kind == kind)
        rows = self._session.execute(query).scalars()
        siblings = [row for row in rows if row.id != exclude_id]
        return sorted(siblings, key=manual_order_key)

    def _renumber_group(self, row_cls, parent_column, parent_id, kind=None) -> None:
        """Assign dense positions 0..n-1 in manual order within a group."""
        for position, row in enumerate(
            self._manual_siblings(row_cls, parent_column, parent_id, kind=kind)
        ):
            row.position = position

    def _append_position(self, row_cls, parent_column, parent_id, kind=None) -> int:
        """The position that appends a new row at the end of a group."""
        return len(self._manual_siblings(row_cls, parent_column, parent_id, kind=kind))

    def _place_in_group(self, row, parent_attr: str, parent_id, index) -> None:
        """Move ``row`` into a group at a manual-order index, renumbering densely.

        ``parent_attr`` is the row attribute holding the parent id
        ("folder_id" for projects and templates, "parent_id" for folders);
        ``index`` None appends at the end. The row's previous group is
        renumbered too when the row changes groups. Folder groups are
        scoped by the folder's ``kind``.
        """
        row_cls = type(row)
        parent_column = getattr(row_cls, parent_attr)
        kind = getattr(row, "kind", None)
        old_parent_id = getattr(row, parent_attr)
        siblings = self._manual_siblings(
            row_cls, parent_column, parent_id, exclude_id=row.id, kind=kind
        )
        if index is None:
            index = len(siblings)
        index = max(0, min(index, len(siblings)))
        siblings.insert(index, row)
        setattr(row, parent_attr, parent_id)
        for position, sibling in enumerate(siblings):
            sibling.position = position
        if old_parent_id != parent_id:
            self._session.flush()
            self._renumber_group(row_cls, parent_column, old_parent_id, kind=kind)

    def _builtin_template_id(self) -> int:
        row = self._session.execute(
            select(CbsTemplateRow.id).where(CbsTemplateRow.is_builtin.is_(True))
        ).scalar_one_or_none()
        if row is None:
            raise ValidationError(tr("built-in CBS template is missing"))
        return row

    def close(self) -> None:
        self._session.close()
        self._engine.dispose()
        self._closed = True

    def _require_open(self) -> None:
        if self._closed:
            raise ResourceClosedError("storage is closed")

    def _commit_unique(self, message: str, **fields: object) -> None:
        """Commit, mapping a uniqueness IntegrityError to a ValidationError.

        ``message`` is the English source pattern of the error text,
        formatted with ``fields`` via ``trf`` — used for the unique
        template-name and unique-entry-code constraints.
        """
        try:
            self._session.commit()
        except IntegrityError:
            self._session.rollback()
            raise ValidationError(trf(message, **fields)) from None

    # -- projects ------------------------------------------------------

    def create_project(
        self,
        name: str,
        cbs_template_id: int | None = None,
        sponsor: str = "",
        project_manager: str = "",
        location: str = "",
        description: str = "",
        folder_id: int | None = None,
        currency_code: str | None = None,
    ) -> Project:
        self._require_open()
        name = require_non_empty(name, "project name")
        if cbs_template_id is None:
            cbs_template_id = self._builtin_template_id()
        folder_id = self._require_folder_parent(folder_id, kind="project")
        if currency_code is None:
            currency_code = self.default_currency_code()
        else:
            self._require_currency(currency_code)
        timestamp = _utcnow_iso()
        row = ProjectRow(
            name=name,
            created_at=timestamp,
            last_modified=timestamp,
            cbs_template_id=cbs_template_id,
            sponsor=sponsor,
            project_manager=project_manager,
            location=location,
            description=description,
            folder_id=folder_id,
            position=self._append_position(ProjectRow, ProjectRow.folder_id, folder_id),
            currency_code=currency_code,
        )
        self._session.add(row)
        self._session.commit()
        return self._to_project(row)

    def update_project(
        self,
        project_id: int,
        name: str,
        cbs_template_id: int | None,
        sponsor: str = "",
        project_manager: str = "",
        location: str = "",
        description: str = "",
        currency_code: str | None = None,
    ) -> Project | None:
        """Update a project's data; return None when it does not exist.

        ``currency_code`` None leaves the project's primary currency
        unchanged; any other value must be the code of an existing currency.
        Changing ``cbs_template_id`` is rejected once the project has line
        items (their CBS codes belong to the current template).
        """
        self._require_open()
        row = self._session.get(ProjectRow, project_id)
        if row is None:
            return None
        if cbs_template_id != row.cbs_template_id:
            line_item_count = self._session.execute(
                select(func.count(LineItemRow.id)).where(LineItemRow.project_id == row.id)
            ).scalar_one()
            if line_item_count:
                raise ValidationError(
                    tr("CBS template cannot be changed while the project has line items")
                )
        row.name = require_non_empty(name, "project name")
        row.cbs_template_id = cbs_template_id
        row.sponsor = sponsor
        row.project_manager = project_manager
        row.location = location
        row.description = description
        if currency_code is not None:
            currency_code = self._require_currency(currency_code)
            if currency_code != row.currency_code:
                self._change_project_currency(row, currency_code)
        self._touch(row)
        self._session.commit()
        return self._to_project(row)

    def _change_project_currency(self, project_row: ProjectRow, new_code: str) -> None:
        """Switch the project's primary currency, converting its rate table.

        Every stored rate (the price of 1 unit of a currency in the old
        primary currency) is divided by the old rate of the new primary
        currency — its stored buy/sell price, or 1.0 when it was the old
        primary or has no stored rate. The new primary's row is removed; the
        old primary gains a row of 1 / factor when line items still use it.
        All line items' converted totals are recomputed afterwards.
        """
        old_code = project_row.currency_code
        rates = {
            row.currency_code: row
            for row in self._session.execute(
                select(ExchangeRateRow).where(
                    ExchangeRateRow.project_id == project_row.id
                )
            ).scalars()
        }

        def old_rate(code: str, attr: str) -> float:
            if code == old_code:
                return 1.0
            rate_row = rates.get(code)
            return float(getattr(rate_row, attr)) if rate_row is not None else 1.0

        factor_buy = old_rate(new_code, "buy_price")
        factor_sell = old_rate(new_code, "sell_price")
        for code, rate_row in rates.items():
            if code == new_code:
                self._session.delete(rate_row)
            else:
                rate_row.buy_price = rate_row.buy_price / factor_buy
                rate_row.sell_price = rate_row.sell_price / factor_sell
        project_row.currency_code = new_code
        project = self._to_project(project_row)
        if old_code and old_code not in rates and old_code in self.used_foreign_currencies(project.id):
            self._session.add(
                ExchangeRateRow(
                    project_id=project.id,
                    currency_code=old_code,
                    buy_price=1.0 / factor_buy,
                    sell_price=1.0 / factor_sell,
                )
            )
        self._recompute_all_item_totals(project)
        self._prune_rate_rows(project)

    def list_projects(self) -> list[Project]:
        self._require_open()
        rows = self._session.execute(
            select(ProjectRow).order_by(ProjectRow.name, ProjectRow.id)
        ).scalars()
        return [self._to_project(row) for row in rows]

    def get_project(self, project_id: int) -> Project | None:
        self._require_open()
        row = self._session.get(ProjectRow, project_id)
        if row is None:
            return None
        return self._to_project(row)

    def delete_project(self, project_id: int) -> None:
        self._require_open()
        row = self._session.get(ProjectRow, project_id)
        if row is not None:
            self._session.delete(row)
            self._session.commit()

    # -- folders ---------------------------------------------------------

    def create_folder(
        self,
        name: str,
        description: str = "",
        parent_id: int | None = None,
        kind: str = "project",
    ) -> Folder:
        """Create a folder inside the parent folder (None = top level).

        ``kind`` is "project" or "template" and scopes the hierarchy: the
        parent folder must belong to the same kind.
        """
        self._require_open()
        if kind not in ("project", "template"):
            raise ValidationError(tr("unknown folder kind"))
        name = require_non_empty(name, "folder name")
        parent_id = self._require_folder_parent(parent_id, kind=kind)
        row = FolderRow(
            name=name,
            description=(description or "").strip(),
            parent_id=parent_id,
            position=self._append_position(FolderRow, FolderRow.parent_id, parent_id, kind=kind),
            kind=kind,
        )
        self._session.add(row)
        self._session.commit()
        return self._to_folder(row)

    def update_folder(
        self, folder_id: int, name: str, description: str = ""
    ) -> Folder | None:
        """Update a folder's name and description; None when it does not exist."""
        self._require_open()
        row = self._session.get(FolderRow, folder_id)
        if row is None:
            return None
        row.name = require_non_empty(name, "folder name")
        row.description = (description or "").strip()
        self._session.commit()
        return self._to_folder(row)

    def get_folder(self, folder_id: int) -> Folder | None:
        self._require_open()
        row = self._session.get(FolderRow, folder_id)
        if row is None:
            return None
        return self._to_folder(row)

    def list_folders(self, kind: str = "project") -> list[Folder]:
        """All folders of the given kind ("project" or "template"), by name."""
        self._require_open()
        rows = self._session.execute(
            select(FolderRow)
            .where(FolderRow.kind == kind)
            .order_by(FolderRow.name, FolderRow.id)
        ).scalars()
        return [self._to_folder(row) for row in rows]

    def delete_folder(self, folder_id: int) -> None:
        """Delete a folder and its subfolders (same kind); contents move to the parent.

        The projects (kind "project") or CBS templates (kind "template")
        contained in the deleted folders are re-assigned to the deleted
        folder's parent (None = top level), so deleting a folder never
        destroys them.
        """
        self._require_open()
        row = self._session.get(FolderRow, folder_id)
        if row is None:
            return
        kind = row.kind
        parent_id = row.parent_id
        subtree = self._subtree_ids(folder_id)
        child_cls = ProjectRow if kind == "project" else CbsTemplateRow
        child_attr = "folder_id"
        children = list(
            self._session.execute(
                select(child_cls).where(getattr(child_cls, child_attr).in_(subtree))
            ).scalars()
        )
        # append the moved children at the end of the parent group, keeping
        # their relative manual order
        children.sort(key=manual_order_key)
        child_column = getattr(child_cls, child_attr)
        next_position = self._append_position(child_cls, child_column, parent_id)
        for child in children:
            setattr(child, child_attr, parent_id)
            child.position = next_position
            next_position += 1
        self._session.flush()
        self._renumber_group(child_cls, child_column, parent_id)
        for current_id in reversed(subtree):  # children before parents
            current = self._session.get(FolderRow, current_id)
            if current is not None:
                self._session.delete(current)
        self._session.commit()

    def move_project(
        self, project_id: int, folder_id: int | None, index: int | None = None
    ) -> Project | None:
        """Assign a project to a folder at a manual-order index (None = end)."""
        self._require_open()
        row = self._session.get(ProjectRow, project_id)
        if row is None:
            return None
        folder_id = self._require_folder_parent(folder_id, kind="project")
        before = (row.folder_id, row.position)
        self._place_in_group(row, "folder_id", folder_id, index)
        if (row.folder_id, row.position) != before:  # a real move updates Last modified
            self._touch(row)
        self._session.commit()
        return self._to_project(row)

    def move_folder(
        self, folder_id: int, parent_id: int | None, index: int | None = None
    ) -> Folder | None:
        """Reparent a folder at a manual-order index; reject cycles.

        The new parent must belong to the folder's own kind (project or
        template folders never mix).
        """
        self._require_open()
        row = self._session.get(FolderRow, folder_id)
        if row is None:
            return None
        parent_id = self._require_folder_parent(parent_id, self_id=folder_id, kind=row.kind)
        self._place_in_group(row, "parent_id", parent_id, index)
        self._session.commit()
        return self._to_folder(row)

    def copy_project(self, project_id: int, folder_id: int | None) -> Project | None:
        """Deep-copy a project with its line items into the target folder."""
        self._require_open()
        row = self._session.get(ProjectRow, project_id)
        if row is None:
            return None
        clone = self._clone_project(row, self._require_folder_parent(folder_id, kind="project"))
        self._session.commit()
        return self._to_project(clone)

    def copy_folder(self, folder_id: int, parent_id: int | None) -> Folder | None:
        """Deep-copy a folder with its subfolders and contained items.

        For kind "project" the copy includes the projects (with line items);
        for kind "template" the CBS templates (with their entries). The new
        parent must belong to the folder's own kind.
        """
        self._require_open()
        row = self._session.get(FolderRow, folder_id)
        if row is None:
            return None
        kind = row.kind
        parent_id = self._require_folder_parent(parent_id, kind=kind)
        id_map: dict[int, int] = {}  # old folder id -> new folder id
        for old_id in self._subtree_ids(folder_id):  # parents before children
            old = self._session.get(FolderRow, old_id)
            new_parent = parent_id if old_id == folder_id else id_map[old.parent_id]
            clone = FolderRow(
                name=old.name,
                description=old.description,
                parent_id=new_parent,
                position=self._append_position(
                    FolderRow, FolderRow.parent_id, new_parent, kind=kind
                ),
                kind=kind,
            )
            self._session.add(clone)
            self._session.flush()
            id_map[old_id] = clone.id
            if kind == "project":
                children = self._session.execute(
                    select(ProjectRow).where(ProjectRow.folder_id == old_id)
                ).scalars()
                for child in children:
                    self._clone_project(child, clone.id)
            else:
                children = self._session.execute(
                    select(CbsTemplateRow).where(CbsTemplateRow.folder_id == old_id)
                ).scalars()
                for child in children:
                    self._clone_template(child, clone.id)
        self._session.commit()
        return self._to_folder(self._session.get(FolderRow, id_map[folder_id]))

    def _clone_project(self, row: ProjectRow, folder_id: int | None) -> ProjectRow:
        """Insert a copy of a project row with its line items into a folder."""
        timestamp = _utcnow_iso()  # the copy is a new object with fresh timestamps
        clone = ProjectRow(
            name=row.name,
            created_at=timestamp,
            last_modified=timestamp,
            cbs_template_id=row.cbs_template_id,
            sponsor=row.sponsor,
            project_manager=row.project_manager,
            location=row.location,
            description=row.description,
            folder_id=folder_id,
            position=self._append_position(ProjectRow, ProjectRow.folder_id, folder_id),
            currency_code=row.currency_code,
        )
        self._session.add(clone)
        self._session.flush()
        for item in row.line_items:
            self._session.add(
                LineItemRow(
                    project_id=clone.id,
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    cbs_code=item.cbs_code,
                    use_unit=item.use_unit,
                    unit_code=item.unit_code,
                    currency_code=item.currency_code,
                    total_default=item.total_default,
                )
            )
        for rate in row.exchange_rates:
            self._session.add(
                ExchangeRateRow(
                    project_id=clone.id,
                    currency_code=rate.currency_code,
                    buy_price=rate.buy_price,
                    sell_price=rate.sell_price,
                )
            )
        return clone

    def _subtree_ids(self, folder_id: int) -> list[int]:
        """The folder id and all descendant folder ids, parents before children.

        Only folders of the same ``kind`` are descendants: project and
        template hierarchies are separate trees in the same table.
        """
        row = self._session.get(FolderRow, folder_id)
        kind = row.kind if row is not None else "project"
        pairs = self._session.execute(
            select(FolderRow.id, FolderRow.parent_id, FolderRow.kind)
        ).all()
        children: dict[int | None, list[int]] = {}
        for current_id, parent_id, row_kind in pairs:
            if row_kind == kind:
                children.setdefault(parent_id, []).append(current_id)
        order: list[int] = []
        stack = [folder_id]
        while stack:
            current = stack.pop()
            order.append(current)
            stack.extend(children.get(current, []))
        return order

    def _require_folder_parent(
        self, parent_id: int | None, self_id: int | None = None, kind: str | None = None
    ) -> int | None:
        """Validate a folder parent reference: exists, not self, no cycle.

        When ``kind`` is given, the parent folder must belong to that kind
        ("project" or "template") — the two hierarchies never mix.
        """
        if parent_id is None:
            return None
        if self_id is not None and parent_id == self_id:
            raise ValidationError(tr("folder cannot be its own parent"))
        parent = self._session.get(FolderRow, parent_id)
        if parent is None or (kind is not None and parent.kind != kind):
            raise ValidationError(tr("folder does not exist"))
        if self_id is not None and parent_id in self._subtree_ids(self_id):
            raise ValidationError(tr("folder parent reference would create a cycle"))
        return parent_id

    # -- currencies ------------------------------------------------------

    def _require_currency(self, code: str) -> str:
        """Validate a currency code reference; return the normalized code."""
        code = require_currency_code(code)
        if self.get_currency(code) is None:
            raise ValidationError(tr("currency does not exist"))
        return code

    def _to_currency(self, row: CurrencyRow) -> Currency:
        """Convert a currency row to the domain model."""
        return Currency(
            id=row.id,
            code=row.code,
            symbol=row.symbol,
            symbol_position=row.symbol_position,
        )

    def list_currencies(self) -> list[Currency]:
        """All configured currencies, ordered by code."""
        self._require_open()
        rows = self._session.execute(
            select(CurrencyRow).order_by(CurrencyRow.code)
        ).scalars()
        return [self._to_currency(row) for row in rows]

    def get_currency(self, code: str) -> Currency | None:
        """The currency with the given code, or None when it does not exist."""
        self._require_open()
        row = self._session.execute(
            select(CurrencyRow).where(CurrencyRow.code == code)
        ).scalars().first()
        return self._to_currency(row) if row is not None else None

    def create_currency(
        self, code: str, symbol: str = "", symbol_position: str = SUFFIX
    ) -> Currency:
        """Create a currency; reject malformed or duplicate codes."""
        self._require_open()
        code = require_currency_code(code)
        symbol_position = require_symbol_position(symbol_position)
        if self.get_currency(code) is not None:
            raise ValidationError(
                trf("currency code {code!r} already exists", code=code)
            )
        row = CurrencyRow(
            code=code, symbol=(symbol or "").strip(), symbol_position=symbol_position
        )
        self._session.add(row)
        self._session.commit()
        return self._to_currency(row)

    def update_currency(
        self, code: str, symbol: str = "", symbol_position: str = SUFFIX
    ) -> Currency | None:
        """Update a currency's symbol and position; None when it does not exist.

        The code itself is immutable: changing it means deleting the currency
        and creating a new one.
        """
        self._require_open()
        row = self._session.execute(
            select(CurrencyRow).where(CurrencyRow.code == code)
        ).scalars().first()
        if row is None:
            return None
        row.symbol = (symbol or "").strip()
        row.symbol_position = require_symbol_position(symbol_position)
        self._session.commit()
        return self._to_currency(row)

    def delete_currency(self, code: str) -> None:
        """Delete a currency; reject when projects still use it."""
        self._require_open()
        row = self._session.execute(
            select(CurrencyRow).where(CurrencyRow.code == code)
        ).scalars().first()
        if row is None:
            return
        in_use = self._session.execute(
            select(func.count(ProjectRow.id)).where(ProjectRow.currency_code == code)
        ).scalar_one()
        item_use = self._session.execute(
            select(func.count(LineItemRow.id)).where(LineItemRow.currency_code == code)
        ).scalar_one()
        rate_use = self._session.execute(
            select(func.count(ExchangeRateRow.id)).where(
                ExchangeRateRow.currency_code == code
            )
        ).scalar_one()
        if in_use or item_use or rate_use:
            raise ValidationError(tr("currency is still in use and cannot be deleted"))
        self._session.delete(row)
        self._session.commit()

    # -- units of measure --------------------------------------------------

    def _require_unit(self, code: str) -> str:
        """Validate a unit-of-measure code reference; return the normalized code."""
        code = require_unit_code(code)
        if self.get_unit(code) is None:
            raise ValidationError(tr("unit of measure does not exist"))
        return code

    def _to_unit(self, row: UnitRow) -> Unit:
        """Convert a unit row to the domain model."""
        return Unit(id=row.id, code=row.code, label=row.label)

    def list_units(self) -> list[Unit]:
        """All configured units of measure, ordered by code."""
        self._require_open()
        rows = self._session.execute(
            select(UnitRow).order_by(UnitRow.code)
        ).scalars()
        return [self._to_unit(row) for row in rows]

    def get_unit(self, code: str) -> Unit | None:
        """The unit of measure with the given code, or None when it does not exist."""
        self._require_open()
        row = self._session.execute(
            select(UnitRow).where(UnitRow.code == code)
        ).scalars().first()
        return self._to_unit(row) if row is not None else None

    def create_unit(self, code: str, label: str = "") -> Unit:
        """Create a unit of measure; reject empty, too long, or duplicate codes."""
        self._require_open()
        code = require_unit_code(code)
        if self.get_unit(code) is not None:
            raise ValidationError(
                trf("unit code {code!r} already exists", code=code)
            )
        row = UnitRow(code=code, label=(label or "").strip())
        self._session.add(row)
        self._commit_unique("unit code {code!r} already exists", code=code)
        return self._to_unit(row)

    def update_unit(self, code: str, label: str = "") -> Unit | None:
        """Update a unit's label; None when it does not exist.

        The code itself is immutable: changing it means deleting the unit
        and creating a new one.
        """
        self._require_open()
        row = self._session.execute(
            select(UnitRow).where(UnitRow.code == code)
        ).scalars().first()
        if row is None:
            return None
        row.label = (label or "").strip()
        self._session.commit()
        return self._to_unit(row)

    def delete_unit(self, code: str) -> None:
        """Delete a unit of measure; reject when line items still use it."""
        self._require_open()
        row = self._session.execute(
            select(UnitRow).where(UnitRow.code == code)
        ).scalars().first()
        if row is None:
            return
        in_use = self._session.execute(
            select(func.count(LineItemRow.id)).where(LineItemRow.unit_code == code)
        ).scalar_one()
        if in_use:
            raise ValidationError(
                tr("unit of measure is still in use and cannot be deleted")
            )
        self._session.delete(row)
        self._session.commit()

    # -- line items ----------------------------------------------------

    def add_line_item(
        self,
        project_id: int,
        description: str,
        quantity: float,
        unit_price: float,
        cbs_code: str = "",
        currency_code: str | None = None,
        notes: str = "",
        unit_code: str | None = None,
        use_unit: bool = True,
    ) -> LineItem:
        """Add a line item; ``currency_code`` None defaults to the project's primary
        currency and ``unit_code`` None/empty stores no unit of measure.

        ``use_unit`` true requires a positive quantity (quantity x unit_price
        applies); false treats the quantity as a direct cost in the item's
        currency (any sign, credits allowed) and ignores the unit price in
        the total.
        """
        self._require_open()
        project = self.get_project(project_id)
        if project is None:
            raise ValidationError(tr("project does not exist"))
        description = (description or "").strip()
        notes = (notes or "").strip()
        unit_price = require_price(float(unit_price))
        if use_unit:
            quantity = require_positive_quantity(float(quantity))
        else:
            quantity = require_price(float(quantity))
        cbs_code = require_cbs_code(cbs_code, self._template_of_project(project))
        if currency_code is None:
            currency_code = project.currency_code
        else:
            currency_code = self._require_currency(currency_code)
        if unit_code:
            unit_code = self._require_unit(unit_code)
        else:
            unit_code = None
        row = LineItemRow(
            project_id=project_id,
            description=description,
            notes=notes,
            quantity=quantity,
            unit_price=unit_price,
            cbs_code=cbs_code,
            use_unit=bool(use_unit),
            unit_code=unit_code,
            currency_code=currency_code,
        )
        self._session.add(row)
        self._session.flush()
        if currency_code and currency_code != project.currency_code:
            self._ensure_rate_row(project.id, currency_code)
        self._recompute_item_total(row, project)
        self._prune_rate_rows(project)
        self._touch(self._session.get(ProjectRow, project_id))
        self._session.commit()
        return self._to_line_item(row)

    def update_line_item(
        self,
        item_id: int,
        description: str,
        quantity: float,
        unit_price: float,
        cbs_code: str = "",
        currency_code: str | None = None,
        notes: str = "",
        unit_code: str | None = None,
        use_unit: bool | None = None,
    ) -> LineItem | None:
        """Update a line item; ``currency_code`` None keeps the item's currency,
        ``unit_code`` None keeps the item's unit of measure (empty string clears
        it), and ``use_unit`` None keeps the item's flag. With ``use_unit`` false
        the quantity is a direct cost in the item's currency (any sign)."""
        self._require_open()
        row = self._session.get(LineItemRow, item_id)
        if row is None:
            return None
        description = (description or "").strip()
        notes = (notes or "").strip()
        unit_price = require_price(float(unit_price))
        if use_unit is None:
            use_unit = bool(row.use_unit)
        if use_unit:
            quantity = require_positive_quantity(float(quantity))
        else:
            quantity = require_price(float(quantity))
        project = self.get_project(row.project_id)
        cbs_code = require_cbs_code(cbs_code, self._template_of_project(project))
        if currency_code is None:
            currency_code = row.currency_code or project.currency_code
        else:
            currency_code = self._require_currency(currency_code)
        row.description = description
        row.notes = notes
        row.quantity = quantity
        row.unit_price = unit_price
        row.cbs_code = cbs_code
        row.use_unit = bool(use_unit)
        row.currency_code = currency_code
        if unit_code is not None:
            row.unit_code = self._require_unit(unit_code) if unit_code else None
        if currency_code and currency_code != project.currency_code:
            self._ensure_rate_row(project.id, currency_code)
        self._recompute_item_total(row, project)
        self._prune_rate_rows(project)
        self._touch(self._session.get(ProjectRow, row.project_id))
        self._session.commit()
        return self._to_line_item(row)

    def delete_line_item(self, item_id: int) -> None:
        self._require_open()
        row = self._session.get(LineItemRow, item_id)
        if row is not None:
            project = self.get_project(row.project_id)
            self._session.delete(row)
            self._session.flush()
            if project is not None:
                self._prune_rate_rows(project)
                self._touch(self._session.get(ProjectRow, row.project_id))
            self._session.commit()

    def line_items_for_project(self, project_id: int) -> list[LineItem]:
        self._require_open()
        rows = self._session.execute(
            select(LineItemRow)
            .where(LineItemRow.project_id == project_id)
            .order_by(LineItemRow.id)
        ).scalars()
        return [self._to_line_item(row) for row in rows]

    def allocations_for_item(self, item_id: int) -> list[LineItemAllocation]:
        """The allocation rows of a line item, in id order."""
        self._require_open()
        rows = self._session.execute(
            select(LineItemAllocationRow)
            .where(LineItemAllocationRow.line_item_id == item_id)
            .order_by(LineItemAllocationRow.id)
        ).scalars()
        return [self._to_allocation(row) for row in rows]

    def allocations_for_project(self, project_id: int) -> dict[int, list[LineItemAllocation]]:
        """Allocation rows of all line items of a project, grouped by line item id."""
        self._require_open()
        rows = self._session.execute(
            select(LineItemAllocationRow)
            .join(LineItemRow, LineItemAllocationRow.line_item_id == LineItemRow.id)
            .where(LineItemRow.project_id == project_id)
            .order_by(LineItemAllocationRow.id)
        ).scalars()
        result: dict[int, list[LineItemAllocation]] = {}
        for row in rows:
            result.setdefault(row.line_item_id, []).append(self._to_allocation(row))
        return result

    def set_allocations(
        self, item_id: int, rows: list[tuple[int | None, int | None, float]]
    ) -> None:
        """Replace a line item's allocation rows.

        ``rows`` are ``(phase_id, subproject_id, quantity)`` triples; the phase
        and subproject must belong to the item's project (None = unassigned),
        each quantity must be positive, and each combination may occur only
        once. The item's quantity is set to the sum of the row quantities and
        its stored converted total is recomputed.
        """
        self._require_open()
        row = self._session.get(LineItemRow, item_id)
        if row is None:
            raise ValidationError(tr("line item does not exist"))
        project = self.get_project(row.project_id)
        if project is None:
            raise ValidationError(tr("project does not exist"))
        phase_ids = {phase.id for phase in self.list_phases(project.id)}
        subproject_ids = {sub.id for sub in self.list_subprojects(project.id)}
        parsed: list[tuple[int | None, int | None, float]] = []
        for phase_id, subproject_id, quantity in rows:
            if phase_id is not None and phase_id not in phase_ids:
                raise ValidationError(tr("phase does not belong to the project"))
            if subproject_id is not None and subproject_id not in subproject_ids:
                raise ValidationError(tr("subproject does not belong to the project"))
            # with use_unit the row holds a quantity (positive); without it a
            # direct cost in the item's currency (any sign, credits allowed)
            if row.use_unit:
                amount = require_positive_quantity(float(quantity))
            else:
                amount = require_price(float(quantity))
            parsed.append((phase_id, subproject_id, amount))
        require_unique_allocation_keys([(p, s) for p, s, _q in parsed])
        for old in list(row.allocations):
            self._session.delete(old)
        self._session.flush()
        for phase_id, subproject_id, quantity in parsed:
            self._session.add(
                LineItemAllocationRow(
                    line_item_id=item_id,
                    phase_id=phase_id,
                    subproject_id=subproject_id,
                    quantity=quantity,
                )
            )
        row.quantity = sum(q for _p, _s, q in parsed)
        self._recompute_item_total(row, project)
        self._touch(self._session.get(ProjectRow, row.project_id))
        self._session.commit()

    def project_total(self, project_id: int) -> float:
        """Project total in the primary currency (sum of converted totals)."""
        self._require_open()
        return compute_total(self.line_items_for_project(project_id))

    # -- subprojects -----------------------------------------------------

    def create_subproject(
        self, project_id: int, name: str, description: str = ""
    ) -> Subproject:
        """Create a subproject of the project; the name must be non-empty."""
        self._require_open()
        if self._session.get(ProjectRow, project_id) is None:
            raise ValidationError(tr("project does not exist"))
        row = SubprojectRow(
            project_id=project_id,
            name=require_non_empty(name, "subproject name"),
            description=(description or "").strip(),
            position=self._append_position(
                SubprojectRow, SubprojectRow.project_id, project_id
            ),
        )
        self._session.add(row)
        self._session.commit()
        return self._to_subproject(row)

    def update_subproject(
        self, subproject_id: int, name: str, description: str = ""
    ) -> Subproject | None:
        """Update a subproject's name and description; the name must be non-empty.

        Returns the updated subproject, or None when it does not exist.
        """
        self._require_open()
        row = self._session.get(SubprojectRow, subproject_id)
        if row is None:
            return None
        row.name = require_non_empty(name, "subproject name")
        row.description = (description or "").strip()
        self._session.commit()
        return self._to_subproject(row)

    def list_subprojects(self, project_id: int) -> list[Subproject]:
        """The project's subprojects in manual order (position, name, id)."""
        self._require_open()
        rows = self._session.execute(
            select(SubprojectRow).where(SubprojectRow.project_id == project_id)
        ).scalars()
        return [
            self._to_subproject(row)
            for row in sorted(rows, key=manual_order_key)
        ]

    def delete_subproject(self, subproject_id: int) -> bool:
        """Delete a subproject and renumber the remaining positions densely."""
        self._require_open()
        row = self._session.get(SubprojectRow, subproject_id)
        if row is None:
            return False
        project_id = row.project_id
        self._session.delete(row)
        self._session.flush()
        self._renumber_group(SubprojectRow, SubprojectRow.project_id, project_id)
        self._session.commit()
        return True

    def reorder_subprojects(self, project_id: int, ordered_ids: list[int]) -> None:
        """Persist a drag'n'drop order: dense positions in the given id order.

        ``ordered_ids`` must be exactly the project's subproject ids.
        """
        self._require_open()
        if self._session.get(ProjectRow, project_id) is None:
            raise ValidationError(tr("project does not exist"))
        rows = {
            row.id: row
            for row in self._session.execute(
                select(SubprojectRow).where(SubprojectRow.project_id == project_id)
            ).scalars()
        }
        if set(ordered_ids) != set(rows) or len(ordered_ids) != len(rows):
            raise ValidationError(tr("invalid subproject order"))
        for position, subproject_id in enumerate(ordered_ids):
            rows[subproject_id].position = position
        self._session.commit()

    def _to_subproject(self, row: SubprojectRow) -> Subproject:
        """Convert a subproject row to the domain model."""
        return Subproject(
            id=row.id,
            project_id=row.project_id,
            name=row.name,
            description=row.description or "",
            position=row.position,
        )

    # -- project phases --------------------------------------------------

    def create_phase(
        self, project_id: int, name: str, description: str = ""
    ) -> Phase:
        """Create a project phase of the project; the name must be non-empty."""
        self._require_open()
        if self._session.get(ProjectRow, project_id) is None:
            raise ValidationError(tr("project does not exist"))
        row = PhaseRow(
            project_id=project_id,
            name=require_non_empty(name, "phase name"),
            description=(description or "").strip(),
            position=self._append_position(PhaseRow, PhaseRow.project_id, project_id),
        )
        self._session.add(row)
        self._session.commit()
        return self._to_phase(row)

    def update_phase(
        self, phase_id: int, name: str, description: str = ""
    ) -> Phase | None:
        """Update a phase's name and description; the name must be non-empty.

        Returns the updated phase, or None when it does not exist.
        """
        self._require_open()
        row = self._session.get(PhaseRow, phase_id)
        if row is None:
            return None
        row.name = require_non_empty(name, "phase name")
        row.description = (description or "").strip()
        self._session.commit()
        return self._to_phase(row)

    def list_phases(self, project_id: int) -> list[Phase]:
        """The project's phases in manual order (position, name, id)."""
        self._require_open()
        rows = self._session.execute(
            select(PhaseRow).where(PhaseRow.project_id == project_id)
        ).scalars()
        return [self._to_phase(row) for row in sorted(rows, key=manual_order_key)]

    def delete_phase(self, phase_id: int) -> bool:
        """Delete a phase and renumber the remaining positions densely."""
        self._require_open()
        row = self._session.get(PhaseRow, phase_id)
        if row is None:
            return False
        project_id = row.project_id
        self._session.delete(row)
        self._session.flush()
        self._renumber_group(PhaseRow, PhaseRow.project_id, project_id)
        self._session.commit()
        return True

    def reorder_phases(self, project_id: int, ordered_ids: list[int]) -> None:
        """Persist a drag'n'drop order: dense positions in the given id order.

        ``ordered_ids`` must be exactly the project's phase ids.
        """
        self._require_open()
        if self._session.get(ProjectRow, project_id) is None:
            raise ValidationError(tr("project does not exist"))
        rows = {
            row.id: row
            for row in self._session.execute(
                select(PhaseRow).where(PhaseRow.project_id == project_id)
            ).scalars()
        }
        if set(ordered_ids) != set(rows) or len(ordered_ids) != len(rows):
            raise ValidationError(tr("invalid phase order"))
        for position, phase_id in enumerate(ordered_ids):
            rows[phase_id].position = position
        self._session.commit()

    def _to_phase(self, row: PhaseRow) -> Phase:
        """Convert a phase row to the domain model."""
        return Phase(
            id=row.id,
            project_id=row.project_id,
            name=row.name,
            description=row.description or "",
            position=row.position,
        )

    # -- exchange rates --------------------------------------------------

    def _to_exchange_rate(self, row: ExchangeRateRow) -> ExchangeRate:
        return ExchangeRate(
            id=row.id,
            project_id=row.project_id,
            currency_code=row.currency_code,
            buy_price=row.buy_price,
            sell_price=row.sell_price,
        )

    def exchange_rates_for_project(self, project_id: int) -> list[ExchangeRate]:
        """The project's exchange-rate rows, ordered by currency code."""
        self._require_open()
        rows = self._session.execute(
            select(ExchangeRateRow)
            .where(ExchangeRateRow.project_id == project_id)
            .order_by(ExchangeRateRow.currency_code)
        ).scalars()
        return [self._to_exchange_rate(row) for row in rows]

    def used_foreign_currencies(self, project_id: int) -> set[str]:
        """Currencies of the project's line items except the primary currency."""
        self._require_open()
        project = self.get_project(project_id)
        default = project.currency_code if project is not None else None
        codes = self._session.execute(
            select(LineItemRow.currency_code).where(LineItemRow.project_id == project_id)
        ).scalars()
        return {code for code in codes if code and code != default}

    def _rate_row(self, project_id: int, currency_code: str) -> ExchangeRateRow | None:
        return self._session.execute(
            select(ExchangeRateRow).where(
                ExchangeRateRow.project_id == project_id,
                ExchangeRateRow.currency_code == currency_code,
            )
        ).scalars().first()

    def _ensure_rate_row(self, project_id: int, currency_code: str) -> None:
        """Create the rate row (buy = sell = 1.0) when a foreign currency is used."""
        if self._rate_row(project_id, currency_code) is None:
            self._session.add(
                ExchangeRateRow(
                    project_id=project_id,
                    currency_code=currency_code,
                    buy_price=1.0,
                    sell_price=1.0,
                )
            )

    def _prune_rate_rows(self, project: Project) -> None:
        """Remove rate rows whose currency no line item of the project uses."""
        used = self.used_foreign_currencies(project.id)
        for rate in self.exchange_rates_for_project(project.id):
            if rate.currency_code not in used:
                row = self._session.get(ExchangeRateRow, rate.id)
                if row is not None:
                    self._session.delete(row)

    def _recompute_item_total(self, row: LineItemRow, project: Project) -> None:
        """Recompute a line item's stored converted total in the primary currency.

        With ``use_unit`` the line total is quantity x unit_price; without it
        the quantity already is the direct cost in the item's currency.
        """
        if row.use_unit:
            amount = row.quantity * row.unit_price
        else:
            amount = row.quantity
        currency = row.currency_code or project.currency_code
        if currency is None or currency == project.currency_code:
            row.total_default = amount
            return
        rate = self._rate_row(project.id, currency)
        buy = rate.buy_price if rate is not None else 1.0
        sell = rate.sell_price if rate is not None else 1.0
        row.total_default = convert_to_default(amount, buy, sell)

    def _recompute_all_item_totals(self, project: Project) -> None:
        """Recompute every line item's converted total of the project."""
        rows = self._session.execute(
            select(LineItemRow).where(LineItemRow.project_id == project.id)
        ).scalars()
        for row in rows:
            self._recompute_item_total(row, project)

    def convert_amount(
        self, project_id: int, currency_code: str | None, amount: float
    ) -> float:
        """Convert an amount in the given currency into the project's primary currency.

        Amounts in the primary currency itself (or with no currency) are
        returned unchanged; foreign amounts use the stored buy/sell rate of
        the currency (1.0 when no row exists), costs (>= 0) at the buy
        price, credits (< 0) at the sell price.
        """
        self._require_open()
        project = self.get_project(project_id)
        if project is None:
            raise ValidationError(tr("project does not exist"))
        if currency_code is None or currency_code == project.currency_code:
            return amount
        rate = self._rate_row(project_id, currency_code)
        buy = rate.buy_price if rate is not None else 1.0
        sell = rate.sell_price if rate is not None else 1.0
        return convert_to_default(amount, buy, sell)

    def set_exchange_rate(
        self, project_id: int, currency_code: str, buy_price: float, sell_price: float
    ) -> ExchangeRate:
        """Set a used foreign currency's buy/sell price and recompute the totals.

        Rejects unknown projects or currencies, the project's primary
        currency, currencies no line item uses, and non-positive prices.
        """
        self._require_open()
        project = self.get_project(project_id)
        if project is None:
            raise ValidationError(tr("project does not exist"))
        currency_code = self._require_currency(currency_code)
        if currency_code == project.currency_code:
            raise ValidationError(tr("currency is the project's primary currency"))
        if currency_code not in self.used_foreign_currencies(project_id):
            raise ValidationError(tr("currency is not used by line items of this project"))
        buy_price = require_positive_rate(float(buy_price), "buy price")
        sell_price = require_positive_rate(float(sell_price), "sell price")
        row = self._rate_row(project_id, currency_code)
        if row is None:
            row = ExchangeRateRow(
                project_id=project_id, currency_code=currency_code
            )
            self._session.add(row)
        row.buy_price = buy_price
        row.sell_price = sell_price
        self._recompute_all_item_totals(project)
        self._session.commit()
        return self._to_exchange_rate(row)

    # -- CBS templates and entries --------------------------------------

    def create_template(
        self,
        name: str,
        description: str = "",
        folder_id: int | None = None,
    ) -> CbsTemplate:
        """Create a user template with a unique name, optionally inside a template folder."""
        self._require_open()
        name = require_template_name(name)
        folder_id = self._require_folder_parent(folder_id, kind="template")
        timestamp = _utcnow_iso()
        row = CbsTemplateRow(
            name=name,
            is_builtin=False,
            created_at=timestamp,
            last_modified=timestamp,
            description=(description or "").strip(),
            folder_id=folder_id,
            position=self._append_position(CbsTemplateRow, CbsTemplateRow.folder_id, folder_id),
        )
        self._session.add(row)
        self._commit_unique("template name {name!r} already exists", name=name)
        return self._to_template(row)

    def list_templates(self) -> list[CbsTemplate]:
        self._require_open()
        rows = self._session.execute(
            select(CbsTemplateRow).order_by(CbsTemplateRow.name, CbsTemplateRow.id)
        ).scalars()
        return [self._to_template(row) for row in rows]

    def get_template(self, template_id: int) -> CbsTemplate | None:
        self._require_open()
        row = self._session.get(CbsTemplateRow, template_id)
        if row is None:
            return None
        return self._to_template(row)

    def rename_template(self, template_id: int, name: str) -> CbsTemplate | None:
        """Rename a template, keeping its description; None when it does not exist."""
        self._require_open()
        row = self._session.get(CbsTemplateRow, template_id)
        if row is None:
            return None
        return self.update_template(template_id, name, row.description)

    def update_template(
        self, template_id: int, name: str, description: str = ""
    ) -> CbsTemplate | None:
        """Update a template's name and description; None when it does not exist."""
        self._require_open()
        row = self._session.get(CbsTemplateRow, template_id)
        if row is None:
            return None
        row.name = require_template_name(name)
        row.description = (description or "").strip()
        self._touch(row)
        self._commit_unique("template name {name!r} already exists", name=row.name)
        return self._to_template(row)

    def move_template(
        self, template_id: int, folder_id: int | None, index: int | None = None
    ) -> CbsTemplate | None:
        """Assign a template to a template folder at a manual-order index (None = end)."""
        self._require_open()
        row = self._session.get(CbsTemplateRow, template_id)
        if row is None:
            return None
        folder_id = self._require_folder_parent(folder_id, kind="template")
        before = (row.folder_id, row.position)
        self._place_in_group(row, "folder_id", folder_id, index)
        if (row.folder_id, row.position) != before:  # a real move updates Last modified
            self._touch(row)
        self._session.commit()
        return self._to_template(row)

    def copy_template(self, template_id: int, folder_id: int | None = None) -> CbsTemplate | None:
        """Deep-copy a template with all its entries into the target folder (None = top level).

        The copy gets a unique name ("<name> (copy)", "<name> (copy 2)", ...);
        entry codes stay identical because codes are unique per template only.
        """
        self._require_open()
        row = self._session.get(CbsTemplateRow, template_id)
        if row is None:
            return None
        folder_id = self._require_folder_parent(folder_id, kind="template")
        clone = self._clone_template(row, folder_id)
        self._session.commit()
        return self._to_template(clone)

    def _clone_template(
        self, row: CbsTemplateRow, folder_id: int | None, name: str | None = None
    ) -> CbsTemplateRow:
        """Insert a copy of a template row with all its entries into a folder."""
        if name is None:
            used = {t.name for t in self.list_templates()}
            name = self._unique_template_name(row.name, used)
        timestamp = _utcnow_iso()  # the copy is a new object with fresh timestamps
        clone = CbsTemplateRow(
            name=name,
            is_builtin=False,
            created_at=timestamp,
            last_modified=timestamp,
            description=row.description,
            folder_id=folder_id,
            position=self._append_position(CbsTemplateRow, CbsTemplateRow.folder_id, folder_id),
        )
        self._session.add(clone)
        self._session.flush()
        entries = sort_entries_tree([self._to_entry(e) for e in row.entries])
        new_rows = []
        for entry in entries:  # tree order: parents before children
            new_row = CbsEntryRow(
                template_id=clone.id,
                code=entry.code,
                description=entry.description,
                parent_id=None,  # remapped below, once the ids are assigned
                position=entry.position,
                entry_type=entry.entry_type,
            )
            self._session.add(new_row)
            new_rows.append((entry, new_row))
        # one flush assigns all ids — a flush per row would freeze the UI on
        # large templates (each flush runs the versioning hook over the session)
        self._session.flush()
        id_map = {entry.id: new_row.id for entry, new_row in new_rows}
        for entry, new_row in new_rows:
            new_row.parent_id = None if entry.parent_id is None else id_map[entry.parent_id]
        return clone

    def _unique_template_name(self, base: str, used: set[str]) -> str:
        """A template name derived from ``base`` that is not in ``used``."""
        name = f"{base} (copy)"
        counter = 2
        while name in used:
            name = f"{base} (copy {counter})"
            counter += 1
        return name

    def delete_template(self, template_id: int) -> None:
        """Delete a user template with its entries.

        The built-in template SHALL NOT be deleted. A template that any
        project still references SHALL NOT be deleted either — deleting raises
        ValidationError instead of silently repointing the projects.
        """
        self._require_open()
        row = self._session.get(CbsTemplateRow, template_id)
        if row is None:
            return
        if row.is_builtin:
            raise ValidationError(tr("built-in CBS template cannot be deleted"))
        used_by_projects = self._session.execute(
            select(func.count(ProjectRow.id)).where(ProjectRow.cbs_template_id == template_id)
        ).scalar_one()
        if used_by_projects:
            raise ValidationError(
                tr("CBS template is used by projects and cannot be deleted")
            )
        self._session.delete(row)
        self._session.commit()

    def add_entry(
        self,
        template_id: int,
        code: str,
        description: str = "",
        parent_id: int | None = None,
        entry_type: str | None = None,
    ) -> CbsEntry:
        """Create an entry with an optional stable cost-type key."""
        self._require_open()
        template = self._session.get(CbsTemplateRow, template_id)
        if template is None:
            raise ValidationError(tr("template does not exist"))
        code = require_entry_code(code)
        parent_id = require_entry_parent(parent_id, self._to_template(template))
        entry_type = require_entry_type(entry_type)
        row = CbsEntryRow(
            template_id=template_id,
            code=code,
            description=(description or "").strip(),
            parent_id=parent_id,
            position=self._next_position(template_id),
            entry_type=entry_type,
        )
        self._session.add(row)
        self._touch(template)
        self._commit_unique("code {code!r} already exists in this template", code=code)
        return self._to_entry(row)

    def update_entry(
        self,
        entry_id: int,
        code: str,
        description: str = "",
        parent_id: int | None = None,
        entry_type: object = _ENTRY_TYPE_UNSET,
    ) -> CbsEntry | None:
        """Update an entry, preserving its type unless a new value is supplied.

        Omitting ``entry_type`` preserves the current value; passing ``None``
        explicitly clears it. All values are validated before any field changes.
        """
        self._require_open()
        row = self._session.get(CbsEntryRow, entry_id)
        if row is None:
            return None
        code = require_entry_code(code)
        parent_id = require_entry_parent(parent_id, self._to_template(row.template), self_id=entry_id)
        if entry_type is not _ENTRY_TYPE_UNSET:
            entry_type = require_entry_type(entry_type)
        row.code = code
        row.description = (description or "").strip()
        row.parent_id = parent_id
        if entry_type is not _ENTRY_TYPE_UNSET:
            row.entry_type = entry_type
        self._touch(row.template)
        self._commit_unique("code {code!r} already exists in this template", code=code)
        return self._to_entry(row)

    def delete_entry(self, entry_id: int) -> None:
        """Delete an entry; its children become top-level entries.

        The reparenting happens via ORM attribute assignment (not a Core
        bulk update) so sqlalchemy-history versions it like any other
        update.
        """
        self._require_open()
        row = self._session.get(CbsEntryRow, entry_id)
        if row is not None:
            children = self._session.execute(
                select(CbsEntryRow).where(CbsEntryRow.parent_id == entry_id)
            ).scalars()
            for child in children:
                child.parent_id = None
            self._session.delete(row)
            self._touch(row.template)
            self._session.commit()

    def entries_for_template(self, template_id: int) -> list[CbsEntry]:
        """All entries of a template in tree order (parents before children)."""
        self._require_open()
        rows = self._session.execute(
            select(CbsEntryRow).where(CbsEntryRow.template_id == template_id)
        ).scalars()
        return sort_entries_tree([self._to_entry(row) for row in rows])

    def _siblings_in_tree_order(self, entry_id: int) -> tuple[CbsEntryRow, list[CbsEntry]]:
        """The entry row and its siblings (same parent) in tree order."""
        row = self._session.get(CbsEntryRow, entry_id)
        if row is None:
            raise ValidationError(tr("entry does not exist"))
        siblings = [
            e
            for e in self.entries_for_template(row.template_id)
            if e.parent_id == row.parent_id
        ]
        return row, siblings

    def move_entry(self, entry_id: int, direction: int) -> CbsEntry | None:
        """Move an entry up (-1) or down (+1) among its siblings.

        No-op at the edges of the sibling group; the new order is persisted.
        """
        self._require_open()
        row = self._session.get(CbsEntryRow, entry_id)
        if row is None:
            return None
        _row, siblings = self._siblings_in_tree_order(entry_id)
        ids = [e.id for e in siblings]
        target = ids.index(entry_id) + (1 if direction > 0 else -1)
        if target < 0 or target >= len(ids):
            return self._to_entry(row)
        other = self._session.get(CbsEntryRow, ids[target])
        row.position, other.position = other.position, row.position
        self._touch(row.template)
        self._session.commit()
        return self._to_entry(row)

    def indent_entry(self, entry_id: int) -> CbsEntry | None:
        """Indent an entry: it becomes the last child of its previous sibling.

        No-op when the entry is the first of its sibling group.
        """
        self._require_open()
        row = self._session.get(CbsEntryRow, entry_id)
        if row is None:
            return None
        _row, siblings = self._siblings_in_tree_order(entry_id)
        index = [e.id for e in siblings].index(entry_id)
        if index == 0:
            return self._to_entry(row)
        previous = siblings[index - 1]
        template = self._to_template(row.template)
        row.parent_id = require_entry_parent(previous.id, template, self_id=entry_id)
        entries = self.entries_for_template(row.template_id)
        child_positions = [
            e.position
            for e in entries
            if e.parent_id == previous.id and e.position is not None
        ]
        row.position = (
            max(child_positions) + 1 if child_positions else (previous.position or 0) + 1
        )
        self._touch(row.template)
        self._session.commit()
        self._renumber_positions(row.template_id)
        self._session.commit()
        return self._to_entry(row)

    def outdent_entry(self, entry_id: int) -> CbsEntry | None:
        """Outdent an entry: it becomes a sibling directly after its former parent.

        No-op for top-level entries.
        """
        self._require_open()
        row = self._session.get(CbsEntryRow, entry_id)
        if row is None:
            return None
        if row.parent_id is None:
            return self._to_entry(row)
        parent = self._session.get(CbsEntryRow, row.parent_id)
        template = self._to_template(row.template)
        row.parent_id = require_entry_parent(parent.parent_id, template, self_id=entry_id)
        row.position = (parent.position or 0) + 1
        self._touch(row.template)
        self._session.commit()
        self._renumber_positions(row.template_id)
        self._session.commit()
        return self._to_entry(row)

    def move_entry_to(self, entry_id: int, parent_id: int | None) -> CbsEntry | None:
        """Move an entry (with its whole subtree) under ``parent_id``.

        The new parent must exist in the same template and must not be the
        entry itself or one of its descendants (cycle check via
        ``require_entry_parent``); the entry is appended at the end of the
        target sibling group and the positions are renumbered.
        ``parent_id=None`` moves the entry to the top level.
        """
        self._require_open()
        row = self._session.get(CbsEntryRow, entry_id)
        if row is None:
            return None
        template = self._to_template(row.template)
        before = (row.parent_id, row.position)
        row.parent_id = require_entry_parent(parent_id, template, self_id=entry_id)
        row.position = self._next_position(row.template_id)
        if (row.parent_id, row.position) != before:  # a real move updates Last modified
            self._touch(row.template)
        self._session.commit()
        self._renumber_positions(row.template_id)
        self._session.commit()
        return self._to_entry(row)

    def copy_entry(self, entry_id: int, parent_id: int | None = None) -> CbsEntry | None:
        """Deep-copy an entry's whole subtree under ``parent_id`` (None = top level).

        Every copied entry gets a fresh code that is unique within the
        template ("<code> (copy)", "<code> (copy 2)", ...); descriptions are
        kept and the parent links are remapped to the copies. Returns the
        copied root entry.
        """
        self._require_open()
        row = self._session.get(CbsEntryRow, entry_id)
        if row is None:
            return None
        template = self._to_template(row.template)
        parent_id = require_entry_parent(parent_id, template)
        entries = self.entries_for_template(row.template_id)  # tree order
        children: dict[int, list[CbsEntry]] = {}
        for entry in entries:
            if entry.parent_id is not None:
                children.setdefault(entry.parent_id, []).append(entry)
        root = next(e for e in entries if e.id == entry_id)
        subtree: list[CbsEntry] = []

        def collect(entry: CbsEntry) -> None:
            subtree.append(entry)
            for child in children.get(entry.id, []):
                collect(child)

        collect(root)
        used = {e.code for e in entries}
        new_rows: list[tuple[CbsEntry, CbsEntryRow]] = []
        for entry in subtree:
            code = self._unique_entry_code(entry.code, used)
            used.add(code)
            new_row = CbsEntryRow(
                template_id=row.template_id,
                code=code,
                description=entry.description,
                parent_id=None,  # remapped below, once the ids are assigned
                position=entry.position,
                entry_type=entry.entry_type,
            )
            self._session.add(new_row)
            new_rows.append((entry, new_row))
        # one flush assigns all ids — a flush per row would freeze the UI on
        # large subtrees (each flush runs the versioning hook over the session)
        self._session.flush()
        id_map = {entry.id: new_row.id for entry, new_row in new_rows}
        for entry, new_row in new_rows:
            new_row.parent_id = parent_id if entry.id == entry_id else id_map[entry.parent_id]
        self._touch(row.template)
        self._session.commit()
        self._renumber_positions(row.template_id)
        self._session.commit()
        return self._to_entry(self._session.get(CbsEntryRow, id_map[entry_id]))

    def _unique_entry_code(self, base: str, used: set[str]) -> str:
        """A code derived from ``base`` that is not in ``used``."""
        code = f"{base} (copy)"
        counter = 2
        while code in used:
            code = f"{base} (copy {counter})"
            counter += 1
        return code

    # -- conversions -----------------------------------------------------

    def _to_project(self, row: ProjectRow) -> Project:
        """Convert a project row to the domain model."""
        return Project(
            id=row.id,
            name=row.name,
            created_at=_parse_timestamp(row.created_at),
            last_modified=_parse_timestamp(row.last_modified),
            cbs_template_id=row.cbs_template_id,
            sponsor=row.sponsor,
            project_manager=row.project_manager,
            location=row.location,
            description=row.description,
            folder_id=row.folder_id,
            position=row.position,
            currency_code=row.currency_code,
            uuid=row.uuid,
        )

    def _to_folder(self, row: FolderRow) -> Folder:
        """Convert a folder row to the domain model."""
        return Folder(
            id=row.id,
            name=row.name,
            description=row.description,
            parent_id=row.parent_id,
            position=row.position,
            kind=row.kind,
        )

    def snapshot(self) -> DatabaseState:
        """Plain-data copy of all data tables: table name -> row id -> columns.

        Reads via Core selects (no ORM objects), so taking a snapshot is
        cheap and never touches the session's identity map. History tables
        are deliberately excluded: they are an append-only audit trail.
        """
        self._require_open()
        state: DatabaseState = {}
        for row_cls in DATA_ROW_CLASSES:
            table = row_cls.__table__
            columns = [column.name for column in table.columns]
            rows = self._session.execute(select(table)).mappings()
            state[table.name] = {
                row["id"]: {column: row[column] for column in columns} for row in rows
            }
        return state

    def _preflight_restore_uuid_identities(self, state: DatabaseState) -> None:
        """Validate every snapshot identity before restore writes any row.

        Unlike startup migration, restores do not accept missing UUIDs: they
        must reuse recorded identities rather than generate replacements.
        """
        projects = state["projects"]
        templates = state["cbs_templates"]
        _validate_uuid_values(
            [(row_id, values.get("uuid")) for row_id, values in projects.items()],
            "projects",
            allow_missing=False,
        )
        _validate_uuid_values(
            [(row_id, values.get("uuid")) for row_id, values in templates.items()],
            "cbs_templates",
            allow_missing=False,
        )
        _validate_builtin_uuid_identities(
            [
                (row_id, values.get("uuid"), bool(values.get("is_builtin")))
                for row_id, values in templates.items()
            ]
        )

    def _preflight_restore_entry_types(self, state: DatabaseState) -> None:
        """Validate every snapshotted CBS entry type before restore writes."""
        for row_id, values in state["cbs_entries"].items():
            try:
                require_entry_type(values.get("entry_type"))
            except ValidationError as error:
                raise ValueError(
                    f"cbs_entries row {row_id} has an invalid entry type"
                ) from error

    def restore(self, state: DatabaseState) -> None:
        """Restore a snapshot taken by ``snapshot()``, rewriting only differences.

        Deletes run child-first, inserts parent-first with their original ids,
        then column updates; everything goes through the ORM so
        sqlalchemy-history versions exactly the changed rows. Rows present in
        both states keep their ids and untouched columns. Snapshot UUIDs and
        entry types are validated before any delete, insert, or update.
        """
        self._require_open()
        self._preflight_restore_uuid_identities(state)
        self._preflight_restore_entry_types(state)
        current = self.snapshot()
        for row_cls in DELETE_ORDER:
            name = row_cls.__table__.name
            for row_id in set(current[name]) - set(state[name]):
                row = self._session.get(row_cls, row_id)
                if row is not None:
                    self._session.delete(row)
            self._session.flush()
        for row_cls in INSERT_ORDER:
            name = row_cls.__table__.name
            for row_id, values in state[name].items():
                if row_id not in current[name]:
                    self._session.add(row_cls(**values))
            self._session.flush()
        for row_cls in UPDATE_ORDER:
            name = row_cls.__table__.name
            for row_id, values in state[name].items():
                if row_id in current[name] and current[name][row_id] != values:
                    row = self._session.get(row_cls, row_id)
                    if row is not None:
                        for column, value in values.items():
                            if getattr(row, column) != value:
                                setattr(row, column, value)
        self._session.commit()

    def _to_template(self, row: CbsTemplateRow) -> CbsTemplate:
        entries = sort_entries_tree([self._to_entry(entry) for entry in row.entries])
        return CbsTemplate(
            id=row.id,
            name=row.name,
            is_builtin=bool(row.is_builtin),
            entries=entries,
            uuid=row.uuid,
            created_at=_parse_timestamp(row.created_at),
            last_modified=_parse_timestamp(row.last_modified),
            description=row.description,
            folder_id=row.folder_id,
            position=row.position,
        )

    def _to_entry(self, row: CbsEntryRow) -> CbsEntry:
        return CbsEntry(
            id=row.id,
            template_id=row.template_id,
            code=row.code,
            description=row.description,
            parent_id=row.parent_id,
            position=row.position,
            entry_type=row.entry_type,
        )

    def _to_line_item(self, row: LineItemRow) -> LineItem:
        return LineItem(
            id=row.id,
            project_id=row.project_id,
            description=row.description,
            notes=row.notes or "",
            quantity=row.quantity,
            unit_price=row.unit_price,
            cbs_code=row.cbs_code,
            use_unit=bool(row.use_unit),
            unit_code=row.unit_code,
            currency_code=row.currency_code,
            total_default=row.total_default,
        )

    def _to_allocation(self, row: LineItemAllocationRow) -> LineItemAllocation:
        return LineItemAllocation(
            id=row.id,
            line_item_id=row.line_item_id,
            phase_id=row.phase_id,
            subproject_id=row.subproject_id,
            quantity=row.quantity,
        )

    def get_project_by_uuid(self, uuid: str) -> Project | None:
        """Return the project with a persistent UUID, if one exists."""
        self._require_open()
        row = self._session.execute(
            select(ProjectRow).where(ProjectRow.uuid == uuid)
        ).scalars().first()
        return self._to_project(row) if row is not None else None

    def get_template_by_uuid(self, uuid: str) -> CbsTemplate | None:
        """Return the CBS template with a persistent UUID, if one exists."""
        self._require_open()
        row = self._session.execute(
            select(CbsTemplateRow).where(CbsTemplateRow.uuid == uuid)
        ).scalars().first()
        return self._to_template(row) if row is not None else None

    def build_project_export(
        self, project_id: int, *, include_template: bool
    ) -> object:
        """Build a neutral export package for one selected project."""
        from pinke.storage_portability import build_project_export as build_export

        return build_export(self, project_id, include_template=include_template)

    def build_template_export(self, template_id: int) -> object:
        """Build a neutral export package for one selected CBS template."""
        from pinke.storage_portability import build_template_export as build_export

        return build_export(self, template_id)

    def inspect_portability_import(
        self,
        package: object,
        *,
        expected_kind: str | None = None,
        target_folder_id: int | None = None,
    ) -> object:
        """Inspect a portable import without writing to the database."""
        from pinke.storage_portability import inspect_import

        return inspect_import(
            self,
            package,
            expected_kind=expected_kind,
            target_folder_id=target_folder_id,
        )

    def apply_portability_import(
        self,
        package: object,
        *,
        expected_kind: str | None = None,
        target_folder_id: int | None = None,
    ) -> object:
        """Apply a portable import atomically after repeating its inspection."""
        from pinke.storage_portability import apply_import

        return apply_import(
            self,
            package,
            expected_kind=expected_kind,
            target_folder_id=target_folder_id,
        )

    def _template_of_project(self, project: Project | None) -> CbsTemplate:
        if project is None or project.cbs_template_id is None:
            raise ValidationError(tr("project has no CBS template"))
        template = self.get_template(project.cbs_template_id)
        if template is None:
            raise ValidationError(tr("project's CBS template does not exist"))
        return template
