"""Read-only Qt view for a project's pivot cost summary."""
from __future__ import annotations

from collections.abc import Container
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pinke.cbs import CbsTemplate, localized_entry_label
from pinke.cost_summary import (
    CostSummaryModel,
    PivotProjection,
    SummaryColumnKey,
    SummaryRowKey,
    build_cost_summary,
)
from pinke.i18n import tr
from pinke.models import Currency, Project
from pinke.ui_columns import ColumnWidths
from pinke.ui_trees import ConfiguredTree, GroupHeaderBand, set_tree_cells
from pinke.uistyle import apply_title_role

if TYPE_CHECKING:
    from pinke.app import MainWindow


class ProjectCostSummaryScreen(QWidget):
    """Present a read-only cost pivot without mutating project data."""

    title_changed = Signal(str)
    """Emitted with the current project name for the containing tab."""

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        """Build the summary controls and their read-only pivot tree."""
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.project: Project | None = None
        self.template: CbsTemplate | None = None
        self.currency: Currency | None = None
        self.model: CostSummaryModel | None = None
        self.projection: PivotProjection | None = None
        self.column_widths: ColumnWidths | None = None
        self._row_items: dict[tuple, QTreeWidgetItem] = {}
        self._value_columns: list[tuple[str, object]] = []
        self._column_keys: list[str] = []
        self._detail_column_indices: dict[SummaryColumnKey, int] = {}
        self._phase_total_columns: dict[int | None, int] = {}
        self._grand_total_column = 0

        self.title_label = QLabel("")
        apply_title_role(self.title_label)
        self.hide_cost_types_switch = QCheckBox(tr("Hide cost-type level"))
        self.hide_phases_switch = QCheckBox(tr("Hide phase level"))
        self.hide_cost_types_switch.toggled.connect(self._on_switch_toggled)
        self.hide_phases_switch.toggled.connect(self._on_switch_toggled)

        self.tree = ConfiguredTree([tr("Cost type / CBS element")])
        self.tree.header().setSectionsClickable(False)
        self.tree.header().setSectionsMovable(False)
        self.tree.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._grand_total_font = QFont(self.tree.font())
        self._grand_total_font.setBold(True)
        self._phase_total_font = QFont(self._grand_total_font)
        self._phase_total_font.setItalic(True)
        self._group_font = QFont(self._grand_total_font)

        self.tree_container = QWidget()
        tree_layout = QVBoxLayout(self.tree_container)
        tree_layout.setContentsMargins(0, 0, 0, 0)
        tree_layout.setSpacing(0)
        self.group_band = GroupHeaderBand(
            self.tree, self.tree_container, interactive=False
        )
        self.group_band.hide()
        tree_layout.addWidget(self.group_band)
        tree_layout.addWidget(self.tree, 1)

        switch_layout = QHBoxLayout()
        switch_layout.addWidget(self.hide_cost_types_switch)
        switch_layout.addWidget(self.hide_phases_switch)
        switch_layout.addStretch(1)
        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addLayout(switch_layout)
        layout.addWidget(self.tree_container, 1)

    def open_project(self, project: Project) -> None:
        """Bind a project, load current storage data, and show its pivot."""
        self.project = project
        self.title_label.setText(project.name)
        self.title_changed.emit(project.name)
        self.model = self._load_model()
        self._rebuild()

    def refresh(self) -> None:
        """Recompute the pivot from current storage, preserving switch states."""
        if self.project is None or self.project.id is None:
            return
        project = self.storage.get_project(self.project.id)
        if project is None:
            return
        self.project = project
        self.title_label.setText(project.name)
        self.title_changed.emit(project.name)
        self.model = self._load_model()
        self._rebuild()

    def retranslate(self) -> None:
        """Retranslate cached content without reloading or changing its facts."""
        self.hide_cost_types_switch.setText(tr("Hide cost-type level"))
        self.hide_phases_switch.setText(tr("Hide phase level"))
        if self.project is not None:
            self.title_label.setText(self.project.name)
        self._rebuild()

    def selected_project_id(self) -> int | None:
        """Return the bound project's ID when one is available."""
        return self.project.id if self.project is not None else None

    def _load_model(self) -> CostSummaryModel:
        """Read all summary inputs once and build the Qt-free model."""
        project = self.project
        if project is None or project.id is None:
            raise ValueError("A persisted project is required")
        self.template = self.storage.get_template(project.cbs_template_id)
        entries = (
            self.storage.entries_for_template(self.template.id)
            if self.template is not None
            else []
        )
        self.currency = (
            self.storage.get_currency(project.currency_code)
            if project.currency_code
            else None
        )
        return build_cost_summary(
            entries,
            self.storage.line_items_for_project(project.id),
            self.storage.allocations_for_project(project.id),
            lambda code, amount: self.storage.convert_amount(
                project.id, code, amount
            ),
            phases=self.storage.list_phases(project.id),
            subprojects=self.storage.list_subprojects(project.id),
        )

    def _on_switch_toggled(self, _checked: bool) -> None:
        """Reproject cached facts when either level switch changes."""
        if self.model is not None:
            self._rebuild()

    def _rebuild(self) -> None:
        """Rebuild the visible projection while preserving width identities."""
        if self.model is None or self.project is None:
            return
        self.projection = self.model.project(
            hide_cost_types=self.hide_cost_types_switch.isChecked(),
            hide_phases=self.hide_phases_switch.isChecked(),
        )
        widths = self.column_widths
        if widths is not None:
            widths.begin_update()
        try:
            self.tree.clear()
            self._row_items = {}
            self._build_columns()
            self._build_rows()
        except Exception:
            if widths is not None:
                widths.end_update()
            raise
        if widths is not None:
            widths.set_column_keys(self._column_keys)
        else:
            self.column_widths = ColumnWidths(
                self.tree,
                self.window.settings,
                f"cost-summary-{self.project.id}",
                column_keys=self._column_keys,
            )

    def _append_column(
        self,
        label: str,
        key: str,
        kind: str,
        identity: object,
        font: QFont | None = None,
    ) -> int:
        """Append one numeric column and return its logical index."""
        column = self.tree.columnCount()
        self.tree.setColumnCount(column + 1)
        header = self.tree.headerItem()
        header.setText(column, label)
        header.setTextAlignment(
            column, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        if font is not None:
            header.setFont(column, font)
        self._column_keys.append(key)
        self._value_columns.append((kind, identity))
        return column

    def _build_columns(self) -> None:
        """Build detail, phase-total, and grand-total columns for the projection."""
        projection = self.projection
        model = self.model
        if projection is None or model is None:
            return
        first_label = (
            tr("CBS element")
            if projection.hide_cost_types
            else tr("Cost type / CBS element")
        )
        self.tree.setColumnCount(1)
        self.tree.setHeaderLabels([first_label])
        self.tree.headerItem().setTextAlignment(
            0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self._column_keys = ["rows"]
        self._value_columns = []
        self._detail_column_indices = {}
        self._phase_total_columns = {}
        band_groups: list[tuple[str, int, int]] = []

        if projection.hide_phases:
            for column_key in projection.columns:
                index = self._append_column(
                    self._subproject_label(column_key.subproject_id),
                    self._detail_key(column_key),
                    "detail",
                    column_key,
                )
                self._detail_column_indices[column_key] = index
            self.group_band.set_groups([])
            self.group_band.hide()
        else:
            for phase_id in model.phase_ids:
                first = self.tree.columnCount()
                for column_key in projection.columns:
                    if column_key.phase_id != phase_id:
                        continue
                    index = self._append_column(
                        self._subproject_label(column_key.subproject_id),
                        self._detail_key(column_key),
                        "detail",
                        column_key,
                    )
                    self._detail_column_indices[column_key] = index
                total_column = self._append_column(
                    tr("Total"),
                    f"phase-total:{self._id_key(phase_id)}",
                    "phase-total",
                    phase_id,
                    self._phase_total_font,
                )
                self._phase_total_columns[phase_id] = total_column
                band_groups.append(
                    (self._phase_label(phase_id), first, total_column)
                )
            self.group_band.set_groups(band_groups)
            self.group_band.setVisible(bool(band_groups))

        self._grand_total_column = self._append_column(
            tr("Grand total"),
            "grand-total",
            "grand-total",
            None,
            self._grand_total_font,
        )
        self.tree.numeric_columns = frozenset(range(1, self.tree.columnCount()))

    def _build_rows(self) -> None:
        """Build cost-type groups, CBS rows, and the bottom total row."""
        projection = self.projection
        if projection is None:
            return
        if projection.hide_cost_types:
            for row in projection.rows:
                self._add_row(
                    self._row_label(row), [row], ("cbs", row)
                )
        else:
            for entry_type in ("direct", "indirect", "reserves", None):
                group_rows = [
                    row for row in projection.rows if row.entry_type == entry_type
                ]
                if not group_rows:
                    continue
                group = self._add_row(
                    self._type_label(entry_type),
                    group_rows,
                    ("cost-type", entry_type),
                    group=True,
                )
                for row in group_rows:
                    self._add_row(
                        self._row_label(row),
                        [row],
                        ("cbs", row),
                        parent=group,
                    )
        self._add_row(
            tr("Grand total"),
            None,
            ("grand-total", None),
            dash_details=False,
            group=True,
        )

    def _add_row(
        self,
        label: str,
        rows: Container[SummaryRowKey] | None,
        role: tuple,
        *,
        parent: QTreeWidgetItem | None = None,
        dash_details: bool = True,
        group: bool = False,
    ) -> QTreeWidgetItem:
        """Add one row whose amounts all come from the current projection."""
        item = QTreeWidgetItem()
        set_tree_cells(
            self.tree,
            item,
            (label, *self._amounts(rows, dash_details)),
            self.currency,
        )
        item.setData(0, Qt.ItemDataRole.UserRole, role)
        if parent is None:
            self.tree.addTopLevelItem(item)
        else:
            parent.addChild(item)
        for column in self._phase_total_columns.values():
            item.setFont(column, self._phase_total_font)
        item.setFont(self._grand_total_column, self._grand_total_font)
        if group:
            item.setFont(0, self._group_font)
            item.setExpanded(True)
        self._row_items[role] = item
        return item

    def _amounts(
        self,
        rows: Container[SummaryRowKey] | None,
        dash_details: bool,
    ) -> list[str | float]:
        """Compute row, group, phase, column, and grand-total amounts."""
        projection = self.projection
        if projection is None:
            return []
        values: list[str | float] = []
        for kind, identity in self._value_columns:
            if kind == "detail":
                amount = projection.total(rows, [identity])
                values.append("-" if dash_details and amount == 0 else amount)
            elif kind == "phase-total":
                columns = [
                    column
                    for column in projection.columns
                    if column.phase_id == identity
                ]
                values.append(projection.total(rows, columns))
            else:
                values.append(projection.total(rows))
        return values

    def _row_label(self, row: SummaryRowKey) -> str:
        """Return a localized top-level CBS label or the Unknown label."""
        if row.top_level_code is None:
            return tr("Unknown")
        if self.template is not None:
            entry = next(
                (
                    candidate
                    for candidate in self.model.entries
                    if candidate.code == row.top_level_code
                ),
                None,
            )
            if entry is not None:
                return localized_entry_label(self.template, entry)
        return row.top_level_code

    def _type_label(self, entry_type: str | None) -> str:
        """Return the localized label of a stable cost-type key."""
        return {
            "direct": tr("Direct"),
            "indirect": tr("Indirect"),
            "reserves": tr("Reserves"),
            None: tr("Not assigned"),
        }[entry_type]

    def _phase_label(self, phase_id: int | None) -> str:
        """Return a configured phase name or the unassigned label."""
        if phase_id is None:
            return tr("Not assigned")
        return next(
            phase.name for phase in self.model.phases if phase.id == phase_id
        )

    def _subproject_label(self, subproject_id: int | None) -> str:
        """Return a configured subproject name or the unassigned label."""
        if subproject_id is None:
            return tr("Not assigned")
        return next(
            subproject.name
            for subproject in self.model.subprojects
            if subproject.id == subproject_id
        )

    def _id_key(self, value: int | None) -> str:
        """Return a stable settings-key component for an optional ID."""
        return "unassigned" if value is None else str(value)

    def _detail_key(self, column: SummaryColumnKey) -> str:
        """Return the stable width key of a projected detail column."""
        phase = "all" if self.projection.hide_phases else self._id_key(column.phase_id)
        return f"detail:{phase}:{self._id_key(column.subproject_id)}"
