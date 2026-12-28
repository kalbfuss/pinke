"""Modal dialogs for pinke: currencies, columns, preferences, subprojects.

Projects and line items are created and edited in the detail panels next to
the overview table and the line-item table (``ProjectEditorPanel`` and
``LineItemEditorPanel`` in ``pinke.panels``), not in modal dialogs; subprojects
are created through ``SubprojectDialog``. The
dialogs validate through the shared rules in ``pinke.validation`` and the
``Storage`` methods, keep themselves open with an error message on invalid
input, and expose their accept logic as plain methods (``save_currency``)
so tests can drive them without a modal event loop. All visible texts go
through ``pinke.i18n.tr()`` and follow the active language.
"""
from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QSettings, Qt, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from pinke.i18n import (
    CUSTOM_SEPARATORS_SETTING_KEY,
    DECIMAL_SEPARATOR_SETTING_KEY,
    DECIMALS_SETTING_KEY,
    GROUP_SEPARATOR_SETTING_KEY,
    LANGUAGE_SETTING_KEY,
    MAX_DECIMALS,
    SYSTEM,
    THOUSANDS_SEPARATOR_SETTING_KEY,
    amount_locale,
    language_choices,
    resolve_number_format,
    tr,
    trf,
)
from pinke.models import Currency, Phase, PREFIX, Project, Subproject, SUFFIX, Unit
from pinke.storage import Storage
from pinke.uistyle import make_error_label
from pinke.ui_helpers import confirm_yes_no, make_line_edit
from pinke.ui_tables import make_table
from pinke.undo import DEFAULT_MAX_UNDO_STEPS, UNDO_STEPS_SETTING_KEY
from pinke.validation import (
    ValidationError,
    parse_number,
    require_currency_code,
    require_distinct_separators,
    require_separator,
    require_symbol_position,
    require_unit_code,
)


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


class ColumnsMenu(QMenu):
    """Popup menu for choosing the visible columns.

    Shown directly under the columns gear button. Lists the configurable
    column definitions (``(key, header msgid, locked)`` tuples — the
    registry, so dynamic group columns never appear; keys in ``exclude_keys``
    are filtered out and never listed) as checkable rows in the current
    order. There is no drag'n'drop reordering of the entries — the column
    order is changed by dragging the header sections. The locked column
    stays checked: it is re-checked when toggled. Every check change is
    applied immediately via ``on_apply(visible_keys, ordered_keys)``;
    excluded keys keep their persisted position in the reported order and
    their persisted visibility. The menu sizes itself automatically to the
    list's content (widest entry, one row per entry) with a margin around
    the list, and its background is the same gray as the other dialogs (the
    application palette's Window color). All texts go through ``tr()``.
    """

    MENU_MARGIN = 6
    """Margin in px around the entry list inside the menu."""

    def __init__(
        self,
        columns: list[tuple[str, str, bool]],
        visible_keys: list[str],
        ordered_keys: list[str],
        on_apply: Callable[[list[str], list[str]], None],
        parent: QWidget | None = None,
        exclude_keys: tuple[str, ...] = (),
    ) -> None:
        super().__init__(parent)
        self._on_apply = on_apply
        self._locked_key = next(
            (key for key, _label, locked in columns if locked), None
        )
        self._excluded = frozenset(exclude_keys)
        self._all_ordered = list(ordered_keys)
        self._all_visible = set(visible_keys)
        by_key = {key: (label, locked) for key, label, locked in columns}

        self.list = QListWidget()
        for key in ordered_keys:
            if key in self._excluded:
                continue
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
        self._fit_to_content()

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(
            self.MENU_MARGIN, self.MENU_MARGIN, self.MENU_MARGIN, self.MENU_MARGIN
        )
        layout.addWidget(self.list)
        action = QWidgetAction(self)
        action.setDefaultWidget(container)
        self.addAction(action)
        self._apply_dialog_background()

    def _fit_to_content(self) -> None:
        """Size the list exactly to its content: widest entry, one row per entry.

        The entry width comes from ``sizeHintForIndex`` (label plus check
        indicator), so translated labels — including longer translations —
        are fully visible; the height fits every row. Scrollbars are switched
        off because the size always fits the content, so no scrollbar steals
        viewport space.
        """
        self.list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        model = self.list.model()
        metrics = self.list.fontMetrics()
        width = max(
            (
                self.list.sizeHintForIndex(model.index(row, 0)).width()
                for row in range(self.list.count())
            ),
            default=metrics.horizontalAdvance("M"),
        )
        height = (
            sum(
                self.list.sizeHintForRow(row)
                for row in range(self.list.count())
            )
            if self.list.count()
            else metrics.height()
        )
        frame = 2 * self.list.frameWidth()
        self.list.setFixedSize(width + frame, height + frame)

    def _apply_dialog_background(self) -> None:
        """Paint the menu and its list in the dialogs' gray (Window color)."""
        window_color = QApplication.palette().color(QPalette.ColorRole.Window).name()
        self.setStyleSheet(
            f"QMenu {{ background-color: {window_color}; }}"
            f"QListWidget {{ background-color: {window_color}; }}"
        )

    def _on_item_changed(self, item: QListWidgetItem) -> None:
        """Keep the locked column checked, then apply the change."""
        if (
            item.data(Qt.ItemDataRole.UserRole) == self._locked_key
            and item.checkState() != Qt.CheckState.Checked
        ):
            item.setCheckState(Qt.CheckState.Checked)
            return
        self._apply()

    def _apply(self) -> None:
        """Report the current visible and ordered keys to the callback."""
        self._on_apply(self.visible_keys(), self.ordered_keys())

    def visible_keys(self) -> list[str]:
        """The keys of the checked columns, in order.

        Excluded keys are not listed in the menu but keep their stored
        visibility in the reported keys.
        """
        checked = {
            self.list.item(row).data(Qt.ItemDataRole.UserRole)
            for row in range(self.list.count())
            if self.list.item(row).checkState() == Qt.CheckState.Checked
        }
        return [
            key
            for key in self._all_ordered
            if key in checked or (key in self._excluded and key in self._all_visible)
        ]

    def ordered_keys(self) -> list[str]:
        """All column keys in the persisted order, excluded keys included."""
        return list(self._all_ordered)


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

        self.code_input = make_line_edit(tr("Code"))
        self.symbol_input = make_line_edit(tr("Symbol"))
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


class SubprojectDialog(QDialog):
    """Modal dialog for adding or editing a subproject: name + description.

    Without ``subproject`` the dialog creates a new subproject of the
    project; with ``subproject`` it edits that subproject's name and
    description (fields prefilled). Accept validates through the storage and
    keeps the dialog open with an error message on invalid input; exposes the
    logic as ``save_subproject`` so tests can drive it without a modal event
    loop (like ``CurrencyDialog``).
    """

    def __init__(
        self,
        storage: Storage,
        project_id: int,
        parent: QWidget | None = None,
        subproject: Subproject | None = None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.project_id = project_id
        self.subproject = subproject
        self.saved_subproject: Subproject | None = None
        self.setWindowTitle(tr("Edit subproject") if subproject else tr("Add subproject"))
        # large enough for a comfortable name and a multi-line description
        self.setMinimumSize(480, 320)

        self.name_input = make_line_edit(tr("Subproject name"))
        self.description_label = QLabel(tr("Description"))
        self.description_edit = QPlainTextEdit()
        self.error_label = make_error_label()
        if subproject is not None:
            self.name_input.setText(subproject.name)
            self.description_edit.setPlainText(subproject.description)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        form = QFormLayout()
        form.addRow(tr("Name"), self.name_input)
        form.addRow(self.description_label, self.description_edit)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)

    def save_subproject(self) -> Subproject | None:
        """Validate the fields and store the subproject (create or update).

        Returns the saved subproject, or None when validation failed (the
        error message is shown in the dialog's error label).
        """
        try:
            if self.subproject is not None:
                saved = self.storage.update_subproject(
                    self.subproject.id,
                    self.name_input.text(),
                    self.description_edit.toPlainText(),
                )
            else:
                saved = self.storage.create_subproject(
                    self.project_id,
                    self.name_input.text(),
                    self.description_edit.toPlainText(),
                )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return None
        if saved is None:
            self.error_label.setText(tr("subproject does not exist"))
            return None
        self.saved_subproject = saved
        self.error_label.setText("")
        return saved

    def accept(self) -> None:
        """Save the subproject, then close; stay open on validation errors."""
        if self.save_subproject() is not None:
            super().accept()


class PhaseDialog(QDialog):
    """Modal dialog for adding or editing a project phase: name + description.

    Without ``phase`` the dialog creates a new phase of the project; with
    ``phase`` it edits that phase's name and description (fields prefilled).
    Accept validates through the storage and keeps the dialog open with an
    error message on invalid input; exposes the logic as ``save_phase`` so
    tests can drive it without a modal event loop (like ``SubprojectDialog``).
    """

    def __init__(
        self,
        storage: Storage,
        project_id: int,
        parent: QWidget | None = None,
        phase: Phase | None = None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.project_id = project_id
        self.phase = phase
        self.saved_phase: Phase | None = None
        self.setWindowTitle(tr("Edit phase") if phase else tr("Add phase"))
        # large enough for a comfortable name and a multi-line description
        self.setMinimumSize(480, 320)

        self.name_input = make_line_edit(tr("Phase name"))
        self.description_label = QLabel(tr("Description"))
        self.description_edit = QPlainTextEdit()
        self.error_label = make_error_label()
        if phase is not None:
            self.name_input.setText(phase.name)
            self.description_edit.setPlainText(phase.description)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        form = QFormLayout()
        form.addRow(tr("Name"), self.name_input)
        form.addRow(self.description_label, self.description_edit)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)

    def save_phase(self) -> Phase | None:
        """Validate the fields and store the phase (create or update).

        Returns the saved phase, or None when validation failed (the error
        message is shown in the dialog's error label).
        """
        try:
            if self.phase is not None:
                saved = self.storage.update_phase(
                    self.phase.id,
                    self.name_input.text(),
                    self.description_edit.toPlainText(),
                )
            else:
                saved = self.storage.create_phase(
                    self.project_id,
                    self.name_input.text(),
                    self.description_edit.toPlainText(),
                )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return None
        if saved is None:
            self.error_label.setText(tr("phase does not exist"))
            return None
        self.saved_phase = saved
        self.error_label.setText("")
        return saved

    def accept(self) -> None:
        """Save the phase, then close; stay open on validation errors."""
        if self.save_phase() is not None:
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

        self.table = make_table(["Code", "Symbol", "Symbol position"], sortable=False)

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
        if not confirm_yes_no(
            self,
            tr("Delete currency"),
            trf('Delete currency "{code}"?', code=currency.code),
        ):
            return
        try:
            self.storage.delete_currency(currency.code)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.refresh()


class UnitDialog(QDialog):
    """Modal dialog for adding a unit of measure or editing its label.

    Without ``unit`` the dialog adds a new unit on accept; with ``unit`` it
    is prefilled and updates that unit's label (the code is read-only —
    changing it means delete + re-add). Accept validates through the shared
    rules and the storage, keeps the dialog open with an error message on
    invalid input, and exposes the logic as ``save_unit`` so tests can drive
    it without a modal event loop (like ``CurrencyDialog``).
    """

    def __init__(
        self,
        storage: Storage,
        parent: QWidget | None = None,
        unit: Unit | None = None,
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.unit = unit
        self.saved_unit: Unit | None = None
        self.setWindowTitle(
            tr("Edit unit") if unit is not None else tr("Add unit")
        )

        self.code_input = make_line_edit(tr("Code"))
        self.label_input = make_line_edit(tr("Label"))
        self.error_label = make_error_label()

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        form = QFormLayout()
        form.addRow(tr("Code"), self.code_input)
        form.addRow(tr("Label"), self.label_input)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)

        if unit is not None:
            self.code_input.setText(unit.code)
            self.code_input.setReadOnly(True)
            self.label_input.setText(unit.label)

    def save_unit(self) -> Unit | None:
        """Validate the fields and create/update the unit in storage.

        Returns the saved unit, or None when validation failed (the error
        message is shown in the dialog's error label).
        """
        try:
            code = require_unit_code(self.code_input.text())
            if self.unit is None:
                saved = self.storage.create_unit(code, self.label_input.text())
            else:
                saved = self.storage.update_unit(self.unit.code, self.label_input.text())
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return None
        if saved is None:
            self.error_label.setText(tr("unit of measure does not exist"))
            return None
        self.saved_unit = saved
        self.error_label.setText("")
        return saved

    def accept(self) -> None:
        """Save the unit, then close; stay open on validation errors."""
        if self.save_unit() is not None:
            super().accept()


class UnitsTab(QWidget):
    """Preferences tab listing the configured units of measure with add/edit/delete.

    The tab operates directly on the storage (unit edits are data changes,
    immediately effective and undoable, like the currencies of the Currencies
    tab). Delete asks for confirmation; storage validation errors (e.g. a
    unit still used by line items) appear in the error label. Unit labels
    are English source texts translated via ``tr()`` when shown.
    """

    def __init__(self, storage: Storage, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.storage = storage
        self._units: list[Unit] = []

        self.table = make_table(["Code", "Label"], sortable=False)

        self.add_button = QPushButton(tr("Add unit"))
        self.edit_button = QPushButton(tr("Edit unit"))
        self.delete_button = QPushButton(tr("Delete unit"))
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
        """Reload the units list from storage into the table."""
        self._units = self.storage.list_units()
        self.table.setRowCount(len(self._units))
        for row, unit in enumerate(self._units):
            self.table.setItem(row, 0, QTableWidgetItem(unit.code))
            self.table.setItem(row, 1, QTableWidgetItem(tr(unit.label)))
        self.error_label.setText("")

    def _selected_unit(self) -> Unit | None:
        """The unit of the selected row, or None when nothing is selected."""
        row = self.table.currentRow()
        if 0 <= row < len(self._units):
            return self._units[row]
        return None

    def _add(self) -> None:
        """Open the add dialog and reload the table on success."""
        dialog = UnitDialog(self.storage, self)
        if dialog.exec() == QDialog.Accepted:
            self.refresh()

    def _edit(self) -> None:
        """Open the edit dialog for the selected unit."""
        unit = self._selected_unit()
        if unit is None:
            self.error_label.setText(tr("select a unit first"))
            return
        dialog = UnitDialog(self.storage, self, unit)
        if dialog.exec() == QDialog.Accepted:
            self.refresh()

    def _delete(self) -> None:
        """Delete the selected unit after confirmation."""
        unit = self._selected_unit()
        if unit is None:
            self.error_label.setText(tr("select a unit first"))
            return
        if not confirm_yes_no(
            self,
            tr("Delete unit"),
            trf('Delete unit "{code}"?', code=unit.code),
        ):
            return
        try:
            self.storage.delete_unit(unit.code)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return
        self.refresh()


class PreferencesDialog(QDialog):
    """Tabbed dialog for application preferences.

    The "General" tab offers the language picker ("System language" the
    default, English, German), the maximum undo steps, and the number format
    for displayed cost amounts: decimal places, thousands separator, and an
    optional custom-separator override (when "Custom separators" is checked,
    the entered decimal and group separator characters replace the locale's;
    otherwise the separators follow the selected language). Accepting
    validates the separators (single characters, distinct), persists
    everything to QSettings (``i18n/language``, ``undo/max_steps``,
    ``format/decimals``, ``format/thousands_separator``,
    ``format/custom_separators``, ``format/decimal_separator``,
    ``format/group_separator``), and the caller applies the settings to the
    running application; on invalid separators the dialog stays open with an
    error message. The "Currencies" tab manages the configured currencies
    directly in the storage (see ``CurrenciesTab``); the "Units of measure"
    tab manages the configured units of measure the same way (see ``UnitsTab``).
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

        saved_decimals, saved_separator, saved_dec, saved_grp = resolve_number_format(
            self.settings
        )
        self.decimals_spin = QSpinBox()
        self.decimals_spin.setRange(0, MAX_DECIMALS)
        self.decimals_spin.setValue(saved_decimals)
        self.separator_check = QCheckBox()
        self.separator_check.setChecked(saved_separator)
        self.format_hint = QLabel(tr("The separators follow the selected language."))

        locale = amount_locale()
        self.custom_separators_check = QCheckBox(tr("Custom separators"))
        self.decimal_separator_edit = make_line_edit(locale.decimalPoint())
        self.decimal_separator_edit.setMaxLength(1)
        self.decimal_separator_edit.setText(
            saved_dec if saved_dec is not None else locale.decimalPoint()
        )
        self.group_separator_edit = make_line_edit(locale.groupSeparator())
        self.group_separator_edit.setMaxLength(1)
        self.group_separator_edit.setText(
            saved_grp if saved_grp is not None else locale.groupSeparator()
        )
        custom = self.settings.value(CUSTOM_SEPARATORS_SETTING_KEY, False)
        if isinstance(custom, str):
            custom = custom.strip().lower() == "true"
        self.custom_separators_check.setChecked(bool(custom))
        self.custom_separators_check.toggled.connect(
            lambda _checked: self._update_separator_fields()
        )
        self._update_separator_fields()
        self.error_label = make_error_label()

        general = QWidget()
        form = QFormLayout(general)
        form.addRow(tr("Language"), self.language_combo)
        form.addRow(tr("Maximum undo steps"), self.undo_steps_spin)
        form.addRow(tr("Decimal places"), self.decimals_spin)
        form.addRow(tr("Thousands separator"), self.separator_check)
        form.addRow(self.custom_separators_check)
        form.addRow(tr("Decimal separator"), self.decimal_separator_edit)
        form.addRow(tr("Group separator"), self.group_separator_edit)
        form.addRow(self.format_hint)
        form.addRow(self.error_label)

        self.currencies_tab = CurrenciesTab(storage, self)
        self.units_tab = UnitsTab(storage, self)

        self.tabs = QTabWidget()
        self.tabs.addTab(general, tr("General"))
        self.tabs.addTab(self.currencies_tab, tr("Currencies"))
        self.tabs.addTab(self.units_tab, tr("Units of measure"))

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

    def selected_decimals(self) -> int:
        """The picked number of decimal places for displayed amounts."""
        return self.decimals_spin.value()

    def selected_thousands_separator(self) -> bool:
        """Whether displayed amounts use a group separator."""
        return self.separator_check.isChecked()

    def selected_custom_separators(self) -> bool:
        """Whether the custom separator characters are active."""
        return self.custom_separators_check.isChecked()

    def selected_decimal_separator(self) -> str:
        """The entered decimal separator character (empty when not customized)."""
        if not self.selected_custom_separators():
            return ""
        return self.decimal_separator_edit.text()

    def selected_group_separator(self) -> str:
        """The entered group separator character (empty when not customized)."""
        if not self.selected_custom_separators():
            return ""
        return self.group_separator_edit.text()

    def _update_separator_fields(self) -> None:
        """Enable the separator fields exactly when custom separators are on."""
        enabled = self.custom_separators_check.isChecked()
        self.decimal_separator_edit.setEnabled(enabled)
        self.group_separator_edit.setEnabled(enabled)

    def save_preferences(self) -> bool:
        """Validate and persist the chosen preferences.

        Returns False (and shows the error in the dialog's error label) when
        the custom separators are invalid; nothing is persisted then.
        """
        try:
            if self.selected_custom_separators():
                decimal = require_separator(
                    self.decimal_separator_edit.text(), "decimal separator"
                )
                group = require_separator(
                    self.group_separator_edit.text(), "group separator"
                )
                require_distinct_separators(decimal, group)
            else:
                decimal = group = ""
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return False
        self.settings.setValue(LANGUAGE_SETTING_KEY, self.selected_language())
        self.settings.setValue(UNDO_STEPS_SETTING_KEY, self.selected_undo_steps())
        self.settings.setValue(DECIMALS_SETTING_KEY, self.selected_decimals())
        self.settings.setValue(
            THOUSANDS_SEPARATOR_SETTING_KEY, self.selected_thousands_separator()
        )
        self.settings.setValue(
            CUSTOM_SEPARATORS_SETTING_KEY, self.selected_custom_separators()
        )
        self.settings.setValue(DECIMAL_SEPARATOR_SETTING_KEY, decimal)
        self.settings.setValue(GROUP_SEPARATOR_SETTING_KEY, group)
        self.settings.sync()
        self.error_label.setText("")
        return True

    def accept(self) -> None:
        """Persist the chosen preferences, then close; stay open on invalid input."""
        if self.save_preferences():
            super().accept()


def _format_rate(value: float) -> str:
    """Plain rate text with up to six decimals; rates are not money amounts."""
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return text if text else "0"


class ExchangeRatesDialog(QDialog):
    """Modal dialog editing one project's exchange-rate table.

    One row per currency used by the project's line items (except the
    project's primary currency): a read-only currency code and editable
    Buy price / Sell price cells (price of 1 unit of the currency in the
    primary currency). Edits are staged in the table only: Save
    (``accept()``) validates and stores all rows via
    ``Storage.set_exchange_rate`` and emits ``rates_changed`` once, staying
    open with an error message on invalid input; Cancel discards all edits
    without touching storage. The dialog is sized so the whole table is
    visible without scrolling. All texts go through ``tr()``/``trf()``.
    """

    rates_changed = Signal()
    """Emitted once after a successful Save stored the edited rates."""

    def __init__(
        self, storage: Storage, parent: QWidget | None, project: Project
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.project = project
        self._syncing = False  # True while the table is rebuilt programmatically

        self.setWindowTitle(tr("Exchange rates"))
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
        # edits are staged in the cells; only a failed Save shows an error
        self.table.itemChanged.connect(lambda _item: self.error_label.setText(""))
        self.error_label = make_error_label()
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.info_label)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)

        self.refresh()
        self._fit_size()

    def refresh(self) -> None:
        """Rebuild the rate table from storage and update the info label."""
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

    def accept(self) -> None:
        """Validate and save all edited prices, then close; stay open on errors."""
        try:
            edits = []
            for row in range(self.table.rowCount()):
                code = self.table.item(row, 0).text()
                buy = parse_number(self.table.item(row, 1).text(), "buy price")
                sell = parse_number(self.table.item(row, 2).text(), "sell price")
                edits.append((code, buy, sell))
            for code, buy, sell in edits:
                self.storage.set_exchange_rate(self.project.id, code, buy, sell)
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return  # stay open, nothing is stored
        self.error_label.setText("")
        self.rates_changed.emit()
        super().accept()

    def _fit_size(self) -> None:
        """Size the dialog so the whole rate table fits without scrolling."""
        self.table.resizeColumnsToContents()
        hint = self.sizeHint()
        header = self.table.horizontalHeader()
        table_width = (
            header.length()
            + self.table.verticalHeader().width()
            + self.table.frameWidth() * 2
        )
        margins = self.layout().contentsMargins()
        self.resize(
            max(hint.width(), table_width + margins.left() + margins.right() + 24),
            max(hint.height(), 240),
        )
