"""Read-only Qt view for a project's pivot cost summary."""
from __future__ import annotations

from collections.abc import Container
from html import escape
from typing import TYPE_CHECKING

from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QFont, QGuiApplication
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
from pinke.i18n import (
    ENGLISH,
    GERMAN,
    amount_locale,
    current_decimals,
    current_language,
    current_thousands_separator,
    decimal_separator_override,
    resolve_rounding_amount,
    tr,
)
from pinke.models import PREFIX, Currency, Project
from pinke.ui_columns import ColumnWidths
from pinke.ui_trees import ConfiguredTree, GroupHeaderBand, set_tree_cells
from pinke.uistyle import apply_title_role

if TYPE_CHECKING:
    from pinke.app import MainWindow

AMOUNT_ROLE = int(Qt.ItemDataRole.UserRole) + 1
"""Item data role holding a cell's raw float amount for the clipboard copy."""

_SPREADSHEET_LOCALE_IDS = {GERMAN: 1031, ENGLISH: 1033}
"""MS locale ids for the ``sdnum`` attribute, keyed by interface language."""


def _invariant_number(value: float) -> str:
    """The value as a locale-independent decimal string (dot, no grouping)."""
    text = repr(float(value))
    if "e" in text or "E" in text:
        text = f"{value:.6f}".rstrip("0").rstrip(".")
    elif text.endswith(".0"):
        text = text[:-2]
    return text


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
        self._collapsed_phases: set[int | None] = set()
        """Phase IDs (None = unassigned) whose detail columns are collapsed."""
        self._band_phase_ids: list[int | None] = []
        """The phase ID of each band span, in band order."""
        self._band_groups: list[tuple[str, int, int]] = []
        """The current band spans as (label, first column, last column)."""

        self.title_label = QLabel("")
        apply_title_role(self.title_label)
        self.hide_cost_types_switch = QCheckBox(tr("Hide cost-type level"))
        self.hide_phases_switch = QCheckBox(tr("Hide phase level"))
        self.rounding_switch = QCheckBox(tr("Round amounts"))
        self.hide_cost_types_switch.toggled.connect(self._on_switch_toggled)
        self.hide_phases_switch.toggled.connect(self._on_switch_toggled)
        self.rounding_switch.toggled.connect(self._on_switch_toggled)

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
        self.group_band = GroupHeaderBand(self.tree, self.tree_container)
        self.group_band.group_clicked.connect(self._on_group_clicked)
        self.group_band.hide()
        tree_layout.addWidget(self.group_band)
        tree_layout.addWidget(self.tree, 1)

        switch_layout = QHBoxLayout()
        switch_layout.addWidget(self.hide_cost_types_switch)
        switch_layout.addWidget(self.hide_phases_switch)
        switch_layout.addWidget(self.rounding_switch)
        switch_layout.addStretch(1)
        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addLayout(switch_layout)
        layout.addWidget(self.tree_container, 1)

    def open_project(self, project: Project) -> None:
        """Bind a project, load current storage data, and show its pivot."""
        self.project = project
        self._collapsed_phases.clear()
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
        self.rounding_switch.setText(tr("Round amounts"))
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

    def _on_group_clicked(self, index: int) -> None:
        """Toggle the clicked phase group's detail columns and rebuild.

        A collapsed phase keeps only its Total column; the columns are
        rebuilt (not hidden), so no gap appears in the table. The state is
        session-only and cleared when another project is opened.
        """
        if index >= len(self._band_phase_ids):
            return
        phase_id = self._band_phase_ids[index]
        if phase_id in self._collapsed_phases:
            self._collapsed_phases.discard(phase_id)
        else:
            self._collapsed_phases.add(phase_id)
        self._rebuild()

    def _rebuild(self) -> None:
        """Rebuild the visible projection while preserving width identities."""
        if self.model is None or self.project is None:
            return
        rounding = (
            resolve_rounding_amount(self.window.settings)
            if self.rounding_switch.isChecked()
            else None
        )
        self.projection = self.model.project(
            hide_cost_types=self.hide_cost_types_switch.isChecked(),
            hide_phases=self.hide_phases_switch.isChecked(),
            rounding=rounding,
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
                stretch_last=False,  # content-fitted columns, no stretch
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
        self._band_phase_ids = []
        self._band_groups = []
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
                if phase_id not in self._collapsed_phases:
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
                self._band_phase_ids.append(phase_id)
            self._band_groups = band_groups
            self.group_band.set_groups(
                band_groups,
                collapsed={
                    index
                    for index, phase_id in enumerate(self._band_phase_ids)
                    if phase_id in self._collapsed_phases
                },
            )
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
        amounts = self._amounts(rows, dash_details)
        set_tree_cells(self.tree, item, (label, *amounts), self.currency)
        for column, value in enumerate(amounts, start=1):
            if isinstance(value, float):
                item.setData(column, AMOUNT_ROLE, value)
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

    def copy_table(self) -> None:
        """Copy the whole pivot table to the system clipboard.

        The clipboard carries two formats of the same grid: an HTML table
        (whose header row reproduces the phase group band with spanning
        cells) that pastes as cells into Excel and LibreOffice Calc, and a
        tab-separated plain-text fallback. Cell texts are copied as
        displayed, with every row in display order.
        """
        mime = QMimeData()
        mime.setHtml(self._table_html())
        mime.setText(self._table_tsv())
        QGuiApplication.clipboard().setMimeData(mime)

    def _copy_grid(
        self,
    ) -> tuple[list[str], list[str], list[list[str | float]]]:
        """Return (column labels, phase labels per column, body rows).

        Column labels are the visible header labels in visual order. Phase
        labels hold the band group's label for each column it covers and ""
        for uncovered columns (the row-label and Grand total columns), so a
        phase header row is emitted exactly when phase groups are shown.
        Body rows hold every row in display order: the raw float for amount
        cells (stored under ``AMOUNT_ROLE``), the displayed text otherwise.
        """
        header = self.tree.header()
        columns = sorted(
            (
                column
                for column in range(header.count())
                if not header.isSectionHidden(column)
            ),
            key=header.visualIndex,
        )
        labels = [self.tree.headerItem().text(column) for column in columns]
        span_labels: dict[int, str] = {}
        for label, first, last in self._band_groups:
            for column in range(first, last + 1):
                span_labels[column] = label
        phase_labels = [span_labels.get(column, "") for column in columns]
        rows: list[list[str | float]] = []

        def walk(item: QTreeWidgetItem) -> None:
            """Append one row and its children in display order."""
            row: list[str | float] = []
            for column in columns:
                value = item.data(column, AMOUNT_ROLE)
                row.append(value if isinstance(value, float) else item.text(column))
            rows.append(row)
            for index in range(item.childCount()):
                walk(item.child(index))

        for index in range(self.tree.topLevelItemCount()):
            walk(self.tree.topLevelItem(index))
        return labels, phase_labels, rows

    def _locale_number(self, value: float) -> str:
        """The value with the active decimal separator, no grouping, full precision.

        Spreadsheet number recognition on text paste is locale-based, so the
        locale's decimal separator lets a matching target application parse
        the cell as a number; omitting grouping avoids separator ambiguity.
        """
        text = _invariant_number(value)
        point = decimal_separator_override() or amount_locale().decimalPoint()
        return text.replace(".", point) if point != "." else text

    def _amount_format_code(self) -> str:
        """The spreadsheet number format code mirroring the displayed amounts.

        The code uses the locale-independent (en-US) separator style both
        applications expect in format codes; the currency token becomes a
        quoted literal so pasted cells display it while staying numeric.
        """
        number = "#,##0" if current_thousands_separator() else "0"
        decimals = current_decimals()
        if decimals:
            number += "." + "0" * decimals
        currency = self.currency
        if currency is None:
            return number
        token = (currency.symbol or currency.code).replace('"', '""')
        if currency.symbol_position == PREFIX:
            return f'"{token} "{number}'
        return f'{number}" {token}"'

    def _amount_cell_html(self, value: float) -> str:
        """One numeric HTML cell with value and format attributes.

        ``sdval``/``sdnum`` are the attributes LibreOffice Calc and Excel
        write and read for numeric cells in their HTML exports
        (locale-independent value plus format code); ``mso-number-format``
        and ``x:num`` are Excel's dialect. The currency lives in the format
        code, so the cell value stays numeric.
        """
        invariant = _invariant_number(value)
        code = self._amount_format_code()
        locale_id = _SPREADSHEET_LOCALE_IDS.get(current_language(), 1033)
        css_code = code.replace("\\", "\\\\").replace('"', '\\"')
        return (
            f'<td sdval="{invariant}"'
            f' sdnum="{locale_id};0;{escape(code)}"'
            f" style='mso-number-format:\"{css_code}\"'"
            f' x:num="{invariant}">'
            f"{escape(self._locale_number(value))}</td>"
        )

    def _table_tsv(self) -> str:
        """Render the current grid as tab-separated plain text.

        The phase header row carries each group's label in the first column
        of its span and empty filler cells elsewhere, the way spreadsheet
        applications copy merged header cells as text. Amount cells carry
        the symbol-free locale number.
        """
        labels, phase_labels, rows = self._copy_grid()
        lines: list[str] = []
        if any(phase_labels):
            phase_row: list[str] = []
            previous: str | None = None
            for label in phase_labels:
                phase_row.append(label if label != previous else "")
                previous = label
            lines.append("\t".join(phase_row))
        lines.append("\t".join(labels))
        lines.extend(
            "\t".join(
                self._locale_number(cell) if isinstance(cell, float) else cell
                for cell in row
            )
            for row in rows
        )
        return "\n".join(lines) + "\n"

    def _table_html(self) -> str:
        """Render the current grid as an HTML table with spanning headers."""
        labels, phase_labels, rows = self._copy_grid()
        parts = ['<table xmlns:x="urn:schemas-microsoft-com:office:excel">']
        if any(phase_labels):
            # the row-label column spans both header rows; each run of
            # equal phase labels becomes one colspan cell (uncovered
            # columns like the Grand total get an empty cell)
            header_cells = [f'<th rowspan="2">{escape(labels[0])}</th>']
            run_label = phase_labels[1]
            run_width = 0
            for label in phase_labels[1:]:
                if label == run_label:
                    run_width += 1
                    continue
                header_cells.append(
                    f'<th colspan="{run_width}">{escape(run_label)}</th>'
                )
                run_label, run_width = label, 1
            header_cells.append(
                f'<th colspan="{run_width}">{escape(run_label)}</th>'
            )
            parts.append("<tr>" + "".join(header_cells) + "</tr>")
            parts.append(
                "<tr>"
                + "".join(f"<th>{escape(label)}</th>" for label in labels[1:])
                + "</tr>"
            )
        else:
            parts.append(
                "<tr>"
                + "".join(f"<th>{escape(label)}</th>" for label in labels)
                + "</tr>"
            )
        for row in rows:
            cells = [
                (
                    self._amount_cell_html(cell)
                    if isinstance(cell, float)
                    else f"<td>{escape(cell)}</td>"
                )
                for cell in row
            ]
            parts.append("<tr>" + "".join(cells) + "</tr>")
        parts.append("</table>")
        return "".join(parts)
