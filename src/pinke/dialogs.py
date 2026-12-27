"""Modal dialogs for pinke: line items, currencies, columns, and preferences.

Projects are created and edited in the detail panel below the overview
table (``ProjectEditorPanel`` in ``pinke.app``), not in a modal dialog.
The dialogs validate through the shared rules in ``pinke.validation`` and the
``Storage`` methods, keep themselves open with an error message on invalid
input, and expose their accept logic as plain methods (``add_line_item``,
``save_currency``) so tests can drive them without a modal event loop. All
visible texts go through ``pinke.i18n.tr()`` and follow the active language.
"""
from __future__ import annotations

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pinke.cbs import INDENT, entry_depths, localized_entry_label
from pinke.i18n import LANGUAGE_SETTING_KEY, SYSTEM, language_choices, tr, trf
from pinke.models import Currency, LineItem, PREFIX, SUFFIX, Project, format_amount
from pinke.storage import Storage
from pinke.uistyle import make_error_label
from pinke.undo import DEFAULT_MAX_UNDO_STEPS, UNDO_STEPS_SETTING_KEY
from pinke.validation import (
    ValidationError,
    parse_number,
    require_currency_code,
    require_symbol_position,
)


def _make_line_edit(hint: str) -> QLineEdit:
    """Single-line text input with a placeholder."""
    field = QLineEdit()
    field.setPlaceholderText(hint)
    return field


class ColumnsDialog(QDialog):
    """Modal dialog for choosing the visible overview columns and their order.

    Receives the column definitions as ``(key, header msgid, locked)``
    tuples, the currently visible keys, and the current column order; the
    columns are listed as checkable rows in that order, and Up/Down buttons
    move the selected row (the same pattern as the CBS entry editor). The
    locked Name column stays checked and first: its row cannot be moved and
    no row can move above it. The owning screen reads ``visible_keys()``
    and ``ordered_keys()`` after acceptance and persists both. All texts go
    through ``tr()``.
    """

    def __init__(
        self,
        columns: list[tuple[str, str, bool]],
        visible_keys: list[str],
        ordered_keys: list[str],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Columns"))
        self._locked_key = next(
            (key for key, _label, locked in columns if locked), None
        )
        by_key = {key: (label, locked) for key, label, locked in columns}

        self.list = QListWidget()
        for key in ordered_keys:
            label, locked = by_key[key]
            item = QListWidgetItem(tr(label))
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsUserCheckable
            )
            item.setCheckState(
                Qt.CheckState.Checked
                if locked or key in visible_keys
                else Qt.CheckState.Unchecked
            )
            self.list.addItem(item)
        self.list.itemChanged.connect(self._on_item_changed)
        self.list.currentRowChanged.connect(self._update_move_buttons)

        self.up_button = QPushButton(tr("Up"))
        self.down_button = QPushButton(tr("Down"))
        self.up_button.clicked.connect(lambda: self._move_current(-1))
        self.down_button.clicked.connect(lambda: self._move_current(1))
        move_buttons = QVBoxLayout()
        move_buttons.addWidget(self.up_button)
        move_buttons.addWidget(self.down_button)
        move_buttons.addStretch(1)

        row = QHBoxLayout()
        row.addWidget(self.list, 1)
        row.addLayout(move_buttons)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(row)
        layout.addWidget(self.buttons)
        self._update_move_buttons()

    def _on_item_changed(self, item: QListWidgetItem) -> None:
        """Keep the locked column checked when the user toggles it."""
        if (
            item.data(Qt.ItemDataRole.UserRole) == self._locked_key
            and item.checkState() != Qt.CheckState.Checked
        ):
            item.setCheckState(Qt.CheckState.Checked)

    def _move_current(self, delta: int) -> None:
        """Move the selected row by delta; the locked first row never moves."""
        row = self.list.currentRow()
        target = row + delta
        if row <= 0 or not 1 <= target < self.list.count():
            return  # the first (locked) row stays first; nothing moves above it
        item = self.list.takeItem(row)
        self.list.insertItem(target, item)
        self.list.setCurrentRow(target)

    def _update_move_buttons(self, *args: object) -> None:
        """Enable Up/Down only when the selected row can actually move."""
        row = self.list.currentRow()
        self.up_button.setEnabled(row > 1)
        self.down_button.setEnabled(0 < row < self.list.count() - 1)

    def visible_keys(self) -> list[str]:
        """The keys of the checked columns, in list order."""
        return [
            self.list.item(row).data(Qt.ItemDataRole.UserRole)
            for row in range(self.list.count())
            if self.list.item(row).checkState() == Qt.CheckState.Checked
        ]

    def ordered_keys(self) -> list[str]:
        """All column keys in list order."""
        return [
            self.list.item(row).data(Qt.ItemDataRole.UserRole)
            for row in range(self.list.count())
        ]


class LineItemDialog(QDialog):
    """Modal dialog for adding a line item to a project or editing an existing one.

    Without ``item`` the dialog adds a new line item on accept; with ``item``
    it is prefilled with that item's values and updates it on accept.
    """

    def __init__(
        self,
        storage: Storage,
        project: Project,
        parent: QWidget | None = None,
        item: LineItem | None = None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.project = project
        self.item = item
        self.created_item: LineItem | None = None
        self.setWindowTitle(tr("Edit item") if item is not None else tr("Add item"))

        self.desc_input = _make_line_edit(tr("Description"))
        self.code_combo = QComboBox()
        self.qty_input = _make_line_edit(tr("Qty"))
        self.price_input = _make_line_edit(tr("Price"))
        self.error_label = make_error_label(self)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        form = QFormLayout()
        form.addRow(tr("Description"), self.desc_input)
        form.addRow(tr("CBS code"), self.code_combo)
        form.addRow(tr("Qty"), self.qty_input)
        form.addRow(tr("Unit price"), self.price_input)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)

        self._load_codes()
        if item is not None:
            self._fill_fields(item)

    def _fill_fields(self, item: LineItem) -> None:
        """Prefill the dialog fields with an existing line item's values."""
        self.desc_input.setText(item.description)
        self.qty_input.setText(f"{item.quantity:g}")
        self.price_input.setText(format_amount(item.unit_price))
        index = self.code_combo.findData(item.cbs_code)
        if index >= 0:
            self.code_combo.setCurrentIndex(index)

    def _load_codes(self) -> None:
        """Fill the CBS code picker with the project template's entries."""
        template = self.storage.get_template(self.project.cbs_template_id)
        entries = self.storage.entries_for_template(template.id) if template else []
        depths = entry_depths(entries)
        self.code_combo.clear()
        for entry in entries:
            self.code_combo.addItem(
                INDENT * depths.get(entry.id, 0)
                + localized_entry_label(template, entry),
                userData=entry.code,
            )
        if self.code_combo.count():
            self.code_combo.setCurrentIndex(0)

    def selected_code(self) -> str:
        """The CBS code of the picked entry, or "" when the picker is empty."""
        data = self.code_combo.currentData()
        return data if data is not None else ""

    def save(self) -> LineItem | None:
        """Add or update the line item from the dialog fields.

        Returns the saved line item, or None after showing the validation
        error in the dialog's error label.
        """
        try:
            quantity = parse_number(self.qty_input.text(), "quantity")
            price = parse_number(self.price_input.text(), "unit price")
            if self.item is None:
                item = self.storage.add_line_item(
                    self.project.id,
                    self.desc_input.text(),
                    quantity,
                    price,
                    self.selected_code(),
                )
            else:
                item = self.storage.update_line_item(
                    self.item.id,
                    self.desc_input.text(),
                    quantity,
                    price,
                    self.selected_code(),
                )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return None
        if item is None:
            self.error_label.setText(tr("line item does not exist"))
            return None
        self.error_label.setText("")
        return item

    def accept(self) -> None:
        """Close with Accept only when the line item was saved successfully."""
        item = self.save()
        if item is not None:
            self.created_item = item
            super().accept()


def _position_label(position: str) -> str:
    """The translated display label of a currency's symbol position."""
    return tr("Before the amount") if position == PREFIX else tr("After the amount")


class CurrencyDialog(QDialog):
    """Modal dialog for adding a currency or editing its symbol and position.

    Without ``currency`` the dialog adds a new currency on accept; with
    ``currency`` it is prefilled and updates that currency (the code is
    read-only — changing it means delete + re-add). Accept validates through
    the shared rules and the storage, keeps the dialog open with an error
    message on invalid input, and exposes the logic as ``save_currency`` so
    tests can drive it without a modal event loop.
    """

    def __init__(
        self,
        storage: Storage,
        parent: QWidget | None = None,
        currency: Currency | None = None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.currency = currency
        self.saved_currency: Currency | None = None
        self.setWindowTitle(
            tr("Edit currency") if currency is not None else tr("Add currency")
        )

        self.code_input = _make_line_edit(tr("Code"))
        self.symbol_input = _make_line_edit(tr("Symbol"))
        self.position_combo = QComboBox()
        self.position_combo.addItem(tr("Before the amount"), userData=PREFIX)
        self.position_combo.addItem(tr("After the amount"), userData=SUFFIX)
        self.error_label = make_error_label()

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        form = QFormLayout()
        form.addRow(tr("Code"), self.code_input)
        form.addRow(tr("Symbol"), self.symbol_input)
        form.addRow(tr("Symbol position"), self.position_combo)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)

        if currency is not None:
            self.code_input.setText(currency.code)
            self.code_input.setReadOnly(True)
            self.symbol_input.setText(currency.symbol)
            index = self.position_combo.findData(currency.symbol_position)
            if index >= 0:
                self.position_combo.setCurrentIndex(index)

    def save_currency(self) -> Currency | None:
        """Validate the fields and create/update the currency in storage.

        Returns the saved currency, or None when validation failed (the
        error message is shown in the dialog's error label).
        """
        try:
            code = require_currency_code(self.code_input.text())
            position = require_symbol_position(str(self.position_combo.currentData()))
            if self.currency is None:
                saved = self.storage.create_currency(
                    code, self.symbol_input.text(), position
                )
            else:
                saved = self.storage.update_currency(
                    self.currency.code, self.symbol_input.text(), position
                )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return None
        self.saved_currency = saved
        self.error_label.setText("")
        return saved

    def accept(self) -> None:
        """Save the currency, then close; stay open on validation errors."""
        if self.save_currency() is not None:
            super().accept()


class CurrenciesTab(QWidget):
    """Preferences tab listing the configured currencies with add/edit/delete.

    The tab operates directly on the storage (currency edits are data
    changes, immediately effective and undoable, unlike the QSettings
    preferences of the General tab). Delete asks for confirmation; storage
    validation errors (e.g. a currency still used by projects) appear in the
    error label.
    """

    def __init__(self, storage: Storage, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.storage = storage
        self._currencies: list[Currency] = []

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(
            [tr("Code"), tr("Symbol"), tr("Symbol position")]
        )
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)

        self.add_button = QPushButton(tr("Add currency"))
        self.edit_button = QPushButton(tr("Edit currency"))
        self.delete_button = QPushButton(tr("Delete currency"))
        self.add_button.clicked.connect(self._add)
        self.edit_button.clicked.connect(self._edit)
        self.delete_button.clicked.connect(self._delete)
        buttons = QHBoxLayout()
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.edit_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch(1)

        self.error_label = make_error_label()
        layout = QVBoxLayout(self)
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        layout.addWidget(self.error_label)

        self.refresh()

    def refresh(self) -> None:
        """Reload the currency list from storage into the table."""
        self._currencies = self.storage.list_currencies()
        self.table.setRowCount(len(self._currencies))
        for row, currency in enumerate(self._currencies):
            self.table.setItem(row, 0, QTableWidgetItem(currency.code))
            self.table.setItem(row, 1, QTableWidgetItem(currency.symbol))
            self.table.setItem(
                row, 2, QTableWidgetItem(_position_label(currency.symbol_position))
            )
        self.error_label.setText("")

    def _selected_currency(self) -> Currency | None:
        """The currency of the selected row, or None when nothing is selected."""
        row = self.table.currentRow()
        if 0 <= row < len(self._currencies):
            return self._currencies[row]
        return None

    def _add(self) -> None:
        """Open the add dialog and reload the table on success."""
        dialog = CurrencyDialog(self.storage, self)
        if dialog.exec() == QDialog.Accepted:
            self.refresh()

    def _edit(self) -> None:
        """Open the edit dialog for the selected currency."""
        currency = self._selected_currency()
        if currency is None:
            self.error_label.setText(tr("select a currency first"))
            return
        dialog = CurrencyDialog(self.storage, self, currency)
        if dialog.exec() == QDialog.Accepted:
            self.refresh()

    def _delete(self) -> None:
        """Delete the selected currency after confirmation."""
        currency = self._selected_currency()
        if currency is None:
            self.error_label.setText(tr("select a currency first"))
            return
        answer = QMessageBox.question(
            self,
            tr("Delete currency"),
            trf('Delete currency "{code}"?', code=currency.code),
            QMessageBox.Yes | QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            self.storage.delete_currency(currency.code)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.refresh()


class PreferencesDialog(QDialog):
    """Tabbed dialog for application preferences.

    The "General" tab offers the language picker ("System language" the
    default, English, German) and the maximum undo steps; accepting persists
    both to QSettings (``i18n/language`` and ``undo/max_steps``) and the
    caller applies them to the running application. The "Currencies" tab
    manages the configured currencies directly in the storage (see
    ``CurrenciesTab``).
    """

    def __init__(
        self, settings: QSettings, storage: Storage, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.storage = storage
        self.setWindowTitle(tr("Preferences"))

        self.language_combo = QComboBox()
        for value, label in language_choices():
            self.language_combo.addItem(label, userData=value)
        saved = str(self.settings.value(LANGUAGE_SETTING_KEY, SYSTEM))
        index = self.language_combo.findData(saved)
        self.language_combo.setCurrentIndex(index if index >= 0 else 0)

        self.undo_steps_spin = QSpinBox()
        self.undo_steps_spin.setRange(0, 999)
        self.undo_steps_spin.setValue(self._saved_undo_steps())

        general = QWidget()
        form = QFormLayout(general)
        form.addRow(tr("Language"), self.language_combo)
        form.addRow(tr("Maximum undo steps"), self.undo_steps_spin)

        self.currencies_tab = CurrenciesTab(storage, self)

        self.tabs = QTabWidget()
        self.tabs.addTab(general, tr("General"))
        self.tabs.addTab(self.currencies_tab, tr("Currencies"))

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.tabs)
        layout.addWidget(self.buttons)

    def _saved_undo_steps(self) -> int:
        """The persisted undo-step limit, falling back to the default."""
        try:
            return int(
                self.settings.value(UNDO_STEPS_SETTING_KEY, DEFAULT_MAX_UNDO_STEPS)
            )
        except (TypeError, ValueError):
            return DEFAULT_MAX_UNDO_STEPS

    def selected_language(self) -> str:
        """The picked preference value ("system", "en", or "de")."""
        return str(self.language_combo.currentData())

    def selected_undo_steps(self) -> int:
        """The picked maximum number of undo steps."""
        return self.undo_steps_spin.value()

    def accept(self) -> None:
        """Persist the chosen preferences, then close with Accept."""
        self.settings.setValue(LANGUAGE_SETTING_KEY, self.selected_language())
        self.settings.setValue(UNDO_STEPS_SETTING_KEY, self.selected_undo_steps())
        self.settings.sync()
        super().accept()
