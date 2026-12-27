"""Exchange rates tab: a project's buy/sell prices against its primary currency."""
from __future__ import annotations
from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QLabel,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from pinke.i18n import tr, trf
from pinke.models import Project
from pinke.ui_tables import make_table, retranslate_table
from pinke.uistyle import apply_title_role, make_error_label
from pinke.validation import ValidationError, parse_number

if TYPE_CHECKING:
    from pinke.app import MainWindow


def _format_rate(value: float) -> str:
    """Plain rate text with up to six decimals; rates are not money amounts."""
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return text if text else "0"


class ExchangeRatesScreen(QWidget):
    """Tab showing and editing one project's exchange-rate table.

    One row per currency used by the project's line items (except the
    project's primary currency): the currency code (read-only) and the
    editable buy/sell price of 1 unit of that currency in the project's
    primary currency. Cell edits are saved immediately via
    ``Storage.set_exchange_rate``; validation errors appear in the error
    label and the table is rebuilt, reverting invalid input.
    """

    title_changed = Signal(str)

    def __init__(self, window: "MainWindow", **kwargs) -> None:
        super().__init__(**kwargs)
        self.window = window
        self.storage = window.storage
        self.project: Project | None = None
        self._syncing = False  # True while the table is rebuilt programmatically

        self.title_label = QLabel("")
        apply_title_role(self.title_label)
        self.info_label = QLabel("")
        self.info_label.setWordWrap(True)
        self.table = make_table(
            ["Currency", "Buy price", "Sell price"],
            numeric_columns=(1, 2),
            sortable=False,
        )
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.SelectedClicked
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        self.table.itemChanged.connect(self._on_item_changed)
        self.error_label = make_error_label()

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.info_label)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.error_label)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all visible texts of this screen."""
        retranslate_table(self.table)
        self.refresh()

    def open_project(self, project: Project) -> None:
        """Bind this tab to a project and show its exchange-rate table."""
        self.project = project
        self.title_label.setText(project.name)
        self.error_label.setText("")
        self.title_changed.emit(project.name)
        self.refresh()

    def refresh(self) -> None:
        """Rebuild the rate table from storage and update the info label."""
        if self.project is None:
            return
        self._syncing = True
        try:
            rates = self.storage.exchange_rates_for_project(self.project.id)
            self.table.setRowCount(len(rates))
            for row, rate in enumerate(rates):
                code_cell = QTableWidgetItem(rate.currency_code)
                code_cell.setFlags(code_cell.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.table.setItem(row, 0, code_cell)
                self.table.setItem(row, 1, QTableWidgetItem(_format_rate(rate.buy_price)))
                self.table.setItem(row, 2, QTableWidgetItem(_format_rate(rate.sell_price)))
            default = self.project.currency_code or ""
            self.info_label.setText(
                trf(
                    "Buy/sell price of 1 unit of each currency in {currency}",
                    currency=default,
                )
            )
        finally:
            self._syncing = False
        self.error_label.setText("")

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        """Save an edited buy/sell price immediately; revert on invalid input."""
        if self._syncing or self.project is None:
            return
        row = item.row()
        code_item = self.table.item(row, 0)
        buy_item = self.table.item(row, 1)
        sell_item = self.table.item(row, 2)
        if code_item is None or buy_item is None or sell_item is None:
            return
        error = ""
        try:
            buy = parse_number(buy_item.text(), "buy price")
            sell = parse_number(sell_item.text(), "sell price")
            self.storage.set_exchange_rate(self.project.id, code_item.text(), buy, sell)
        except ValidationError as exc:
            error = str(exc)
        self.refresh()  # rebuild: normalizes valid input, reverts invalid input
        if error:
            self.error_label.setText(error)
