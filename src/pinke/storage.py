"""SQLite-backed storage for pinke, accessed exclusively via SQLAlchemy."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    Boolean,
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
    inspect,
    select,
    update,
)
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.exc import IntegrityError, ResourceClosedError
from sqlalchemy.orm import Session, declarative_base, relationship

from pinke.bkp_seed import BKP_SEED_ENTRIES
from pinke.cbs import DEFAULT_TEMPLATE_NAME, CbsEntry, CbsTemplate, sort_entries_tree
from pinke.models import LineItem, Project
from pinke.models import project_total as compute_total
from pinke.validation import (
    ValidationError,
    require_cbs_code,
    require_entry_code,
    require_entry_parent,
    require_non_empty,
    require_non_negative_price,
    require_positive_quantity,
    require_template_name,
)

Base = declarative_base()


class ProjectRow(Base):
    """ORM row for the projects table."""

    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    created_at = Column(
        String, nullable=False, default=lambda: datetime.now(timezone.utc).isoformat()
    )
    cbs_template_id = Column(Integer, ForeignKey("cbs_templates.id"), nullable=True)
    line_items = relationship(
        "LineItemRow", cascade="all, delete-orphan", back_populates="project"
    )
    template = relationship("CbsTemplateRow")


class LineItemRow(Base):
    """ORM row for the line_items table."""

    __tablename__ = "line_items"
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    description = Column(String, nullable=False)
    quantity = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=False)
    cbs_code = Column(String, nullable=False, server_default="", default="")
    project = relationship("ProjectRow", back_populates="line_items")


class CbsTemplateRow(Base):
    """ORM row for the cbs_templates table."""

    __tablename__ = "cbs_templates"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False, unique=True)
    is_builtin = Column(Boolean, nullable=False, default=False)
    entries = relationship(
        "CbsEntryRow", cascade="all, delete-orphan", back_populates="template"
    )


class CbsEntryRow(Base):
    """ORM row for the cbs_entries table: one position of a CBS template.

    ``parent_id`` references another entry of the same template (the parent
    position in the hierarchy); NULL marks a top-level entry.
    """

    __tablename__ = "cbs_entries"
    __table_args__ = (UniqueConstraint("template_id", "code"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    template_id = Column(
        Integer, ForeignKey("cbs_templates.id", ondelete="CASCADE"), nullable=False
    )
    code = Column(String, nullable=False)
    description = Column(String, nullable=False, server_default="", default="")
    parent_id = Column(Integer, ForeignKey("cbs_entries.id"), nullable=True)
    template = relationship("CbsTemplateRow", back_populates="entries")


class Storage:
    """CRUD access to the pinke SQLite database, exclusively via SQLAlchemy."""

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self._engine = create_engine(f"sqlite:///{self.path}")
        Base.metadata.create_all(self._engine, checkfirst=True)
        self._migrate()
        self._session = Session(self._engine)
        self._closed = False
        self._sync_builtin_template()
        self._backfill_project_templates()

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

    def _sync_builtin_template(self) -> None:
        """Synchronize the built-in template with the bundled BKP seed.

        Creates the built-in SIA BKP template when missing, inserts seed
        entries whose code is not yet present, refreshes the official title
        and parent link of seed entries, and keeps user-added entries.
        Parent links are set in a second pass once all rows have ids.
        """
        row = self._session.execute(
            select(CbsTemplateRow).where(CbsTemplateRow.is_builtin.is_(True))
        ).scalar_one_or_none()
        if row is None:
            row = CbsTemplateRow(name=DEFAULT_TEMPLATE_NAME, is_builtin=True)
            self._session.add(row)
            self._session.flush()
        existing = {entry.code: entry for entry in row.entries}
        for code, title, _parent_code in BKP_SEED_ENTRIES:
            entry = existing.get(code)
            if entry is None:
                entry = CbsEntryRow(template_id=row.id, code=code, description=title)
                self._session.add(entry)
                existing[code] = entry
            else:
                entry.description = title
        self._session.flush()
        for code, _title, parent_code in BKP_SEED_ENTRIES:
            if parent_code is None:
                continue
            entry = existing.get(code)
            parent = existing.get(parent_code)
            if entry is not None and parent is not None:
                entry.parent_id = parent.id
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

    def _builtin_template_id(self) -> int:
        row = self._session.execute(
            select(CbsTemplateRow.id).where(CbsTemplateRow.is_builtin.is_(True))
        ).scalar_one_or_none()
        if row is None:
            raise ValidationError("built-in CBS template is missing")
        return row

    def close(self) -> None:
        self._session.close()
        self._engine.dispose()
        self._closed = True

    def _require_open(self) -> None:
        if self._closed:
            raise ResourceClosedError("storage is closed")

    # -- projects ------------------------------------------------------

    def create_project(self, name: str, cbs_template_id: int | None = None) -> Project:
        self._require_open()
        name = require_non_empty(name, "project name")
        if cbs_template_id is None:
            cbs_template_id = self._builtin_template_id()
        row = ProjectRow(name=name, cbs_template_id=cbs_template_id)
        self._session.add(row)
        self._session.commit()
        return Project(id=row.id, name=row.name, cbs_template_id=row.cbs_template_id)

    def list_projects(self) -> list[Project]:
        self._require_open()
        rows = self._session.execute(
            select(ProjectRow).order_by(ProjectRow.name, ProjectRow.id)
        ).scalars()
        return [
            Project(id=row.id, name=row.name, cbs_template_id=row.cbs_template_id)
            for row in rows
        ]

    def get_project(self, project_id: int) -> Project | None:
        self._require_open()
        row = self._session.get(ProjectRow, project_id)
        if row is None:
            return None
        return Project(id=row.id, name=row.name, cbs_template_id=row.cbs_template_id)

    def delete_project(self, project_id: int) -> None:
        self._require_open()
        row = self._session.get(ProjectRow, project_id)
        if row is not None:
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
    ) -> LineItem:
        self._require_open()
        project = self.get_project(project_id)
        if project is None:
            raise ValidationError("project does not exist")
        description = require_non_empty(description, "description")
        quantity = require_positive_quantity(float(quantity))
        unit_price = require_non_negative_price(float(unit_price))
        cbs_code = require_cbs_code(cbs_code, self._template_of_project(project))
        row = LineItemRow(
            project_id=project_id,
            description=description,
            quantity=quantity,
            unit_price=unit_price,
            cbs_code=cbs_code,
        )
        self._session.add(row)
        self._session.commit()
        return self._to_line_item(row)

    def update_line_item(
        self,
        item_id: int,
        description: str,
        quantity: float,
        unit_price: float,
        cbs_code: str = "",
    ) -> LineItem | None:
        self._require_open()
        row = self._session.get(LineItemRow, item_id)
        if row is None:
            return None
        description = require_non_empty(description, "description")
        quantity = require_positive_quantity(float(quantity))
        unit_price = require_non_negative_price(float(unit_price))
        project = self.get_project(row.project_id)
        cbs_code = require_cbs_code(cbs_code, self._template_of_project(project))
        row.description = description
        row.quantity = quantity
        row.unit_price = unit_price
        row.cbs_code = cbs_code
        self._session.commit()
        return self._to_line_item(row)

    def delete_line_item(self, item_id: int) -> None:
        self._require_open()
        row = self._session.get(LineItemRow, item_id)
        if row is not None:
            self._session.delete(row)
            self._session.commit()

    def line_items_for_project(self, project_id: int) -> list[LineItem]:
        self._require_open()
        rows = self._session.execute(
            select(LineItemRow)
            .where(LineItemRow.project_id == project_id)
            .order_by(LineItemRow.id)
        ).scalars()
        return [self._to_line_item(row) for row in rows]

    def project_total(self, project_id: int) -> float:
        self._require_open()
        return compute_total(self.line_items_for_project(project_id))

    # -- CBS templates and entries --------------------------------------

    def create_template(self, name: str) -> CbsTemplate:
        self._require_open()
        name = require_template_name(name)
        row = CbsTemplateRow(name=name, is_builtin=False)
        self._session.add(row)
        try:
            self._session.commit()
        except IntegrityError:
            self._session.rollback()
            raise ValidationError(f"template name {name!r} already exists") from None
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
        self._require_open()
        row = self._session.get(CbsTemplateRow, template_id)
        if row is None:
            return None
        name = require_template_name(name)
        row.name = name
        try:
            self._session.commit()
        except IntegrityError:
            self._session.rollback()
            raise ValidationError(f"template name {name!r} already exists") from None
        return self._to_template(row)

    def delete_template(self, template_id: int) -> None:
        self._require_open()
        row = self._session.get(CbsTemplateRow, template_id)
        if row is None:
            return
        if row.is_builtin:
            raise ValidationError("built-in CBS template cannot be deleted")
        builtin_id = self._builtin_template_id()
        projects = self._session.execute(
            select(ProjectRow).where(ProjectRow.cbs_template_id == template_id)
        ).scalars()
        for project in projects:
            project.cbs_template_id = builtin_id
        self._session.delete(row)
        self._session.commit()

    def add_entry(
        self, template_id: int, code: str, description: str = "", parent_id: int | None = None
    ) -> CbsEntry:
        self._require_open()
        template = self._session.get(CbsTemplateRow, template_id)
        if template is None:
            raise ValidationError("template does not exist")
        code = require_entry_code(code)
        parent_id = require_entry_parent(parent_id, self._to_template(template))
        row = CbsEntryRow(
            template_id=template_id,
            code=code,
            description=(description or "").strip(),
            parent_id=parent_id,
        )
        self._session.add(row)
        try:
            self._session.commit()
        except IntegrityError:
            self._session.rollback()
            raise ValidationError(
                f"code {code!r} already exists in this template"
            ) from None
        return self._to_entry(row)

    def update_entry(
        self,
        entry_id: int,
        code: str,
        description: str = "",
        parent_id: int | None = None,
    ) -> CbsEntry | None:
        self._require_open()
        row = self._session.get(CbsEntryRow, entry_id)
        if row is None:
            return None
        code = require_entry_code(code)
        parent_id = require_entry_parent(parent_id, self._to_template(row.template), self_id=entry_id)
        row.code = code
        row.description = (description or "").strip()
        row.parent_id = parent_id
        try:
            self._session.commit()
        except IntegrityError:
            self._session.rollback()
            raise ValidationError(
                f"code {code!r} already exists in this template"
            ) from None
        return self._to_entry(row)

    def delete_entry(self, entry_id: int) -> None:
        """Delete an entry; its children become top-level entries."""
        self._require_open()
        row = self._session.get(CbsEntryRow, entry_id)
        if row is not None:
            self._session.execute(
                update(CbsEntryRow)
                .where(CbsEntryRow.parent_id == entry_id)
                .values(parent_id=None)
            )
            self._session.delete(row)
            self._session.commit()

    def entries_for_template(self, template_id: int) -> list[CbsEntry]:
        """All entries of a template in tree order (parents before children)."""
        self._require_open()
        rows = self._session.execute(
            select(CbsEntryRow).where(CbsEntryRow.template_id == template_id)
        ).scalars()
        return sort_entries_tree([self._to_entry(row) for row in rows])

    # -- conversions -----------------------------------------------------

    def _to_template(self, row: CbsTemplateRow) -> CbsTemplate:
        entries = sort_entries_tree([self._to_entry(entry) for entry in row.entries])
        return CbsTemplate(
            id=row.id,
            name=row.name,
            is_builtin=bool(row.is_builtin),
            entries=entries,
        )

    def _to_entry(self, row: CbsEntryRow) -> CbsEntry:
        return CbsEntry(
            id=row.id,
            template_id=row.template_id,
            code=row.code,
            description=row.description,
            parent_id=row.parent_id,
        )

    def _to_line_item(self, row: LineItemRow) -> LineItem:
        return LineItem(
            id=row.id,
            project_id=row.project_id,
            description=row.description,
            quantity=row.quantity,
            unit_price=row.unit_price,
            cbs_code=row.cbs_code,
        )

    def _template_of_project(self, project: Project | None) -> CbsTemplate:
        if project is None or project.cbs_template_id is None:
            raise ValidationError("project has no CBS template")
        template = self.get_template(project.cbs_template_id)
        if template is None:
            raise ValidationError("project's CBS template does not exist")
        return template
