"""Detail panels for projects, folders, and line items: pure
presentation and user input next to their tables or trees.
"""
from __future__ import annotations
from PySide6.QtCore import QSettings, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from pinke.cbs import INDENT, entry_depths, leaf_entry_codes, localized_entry_label
from pinke.i18n import tr
from pinke.models import Folder, LineItem, Project, format_amount
from pinke.validation import ValidationError, parse_number
from pinke.uistyle import make_error_label
from pinke.storage import Storage
from pinke.ui_helpers import (
    DEFAULT_DESCRIPTION_HEIGHT,
    DEFAULT_FOLDER_DESCRIPTION_HEIGHT,
    DESCRIPTION_HEIGHT_SETTING_KEY,
    DescriptionField,
    FOLDER_DESCRIPTION_HEIGHT_SETTING_KEY,
    TOP_LEVEL_LABEL,
)

def _folder_picker_entries(folders: list[Folder]) -> list[tuple[Folder, int]]:
    """Folders in hierarchical order (parents first, siblings by name) with depths.

    The project panel's folder picker lists the folders this way, indented
    by depth, so the hierarchy is visible without opening the overview tree.
    """
    children: dict[int | None, list[Folder]] = {}
    for folder in folders:
        children.setdefault(folder.parent_id, []).append(folder)
    for siblings in children.values():
        siblings.sort(key=lambda folder: (folder.name, folder.id or 0))
    entries: list[tuple[Folder, int]] = []

    def walk(parent_id: int | None, depth: int) -> None:
        for folder in children.get(parent_id, []):
            entries.append((folder, depth))
            walk(folder.id, depth + 1)

    walk(None, 0)
    return entries


def fill_currency_combo(combo: QComboBox, storage: Storage) -> None:
    """Fill a currency picker with the configured currencies as "CODE (symbol)"."""
    combo.clear()
    for currency in storage.list_currencies():
        label = currency.code
        if currency.symbol:
            label = f"{currency.code} ({currency.symbol})"
        combo.addItem(label, userData=currency.code)


def selected_currency_code(combo: QComboBox) -> str | None:
    """The code of the picked currency, or None when the picker is empty."""
    data = combo.currentData()
    return str(data) if data is not None else None


class EditorPanelBase(QWidget):
    """Shared scaffolding of the editor panels.

    Owns the close button (created first so the default tab order matches
    the visual order: the close symbol sits topmost in the panel), the error
    label, the Save/Delete buttons, the ``shown`` signal, the ``creating``
    mode flag, ``set_error()``, and ``showEvent``. Subclasses add their
    specific fields in ``__init__`` and implement ``retranslate()``.
    """

    shown = Signal()
    """Emitted from showEvent; the screen uses it to restore the panel width."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.creating = True
        """True in create mode, False when editing an existing entity."""

        # Created first so the default tab order (creation order) matches the
        # visual order: the close symbol sits topmost in the panel.
        self.close_button = QToolButton()
        self.close_button.setText("×")
        self.close_button.setAutoRaise(True)
        self.close_button.setMinimumSize(24, 24)  # WCAG 2.5.8 minimum target

        self.error_label = make_error_label()
        self.save_button = QPushButton()
        self.delete_button = QPushButton()

    def add_action_buttons(self, layout: QVBoxLayout) -> None:
        """Append the Save/Delete button row to the panel's main layout."""
        buttons = QHBoxLayout()
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch(1)
        layout.addLayout(buttons)

    def set_error(self, text: str) -> None:
        """Show a validation message in the panel's error label."""
        self.error_label.setText(text)

    def showEvent(self, event) -> None:
        """Emit ``shown`` so the screen can restore the panel width."""
        super().showEvent(event)
        self.shown.emit()


class ProjectEditorPanel(EditorPanelBase):
    """Editable detail panel right of the project tree: all data + actions.

    Two modes: editing an existing project (``show_project``) and creating a
    new one (``show_new``). The panel is pure presentation and user input;
    the owning ``ProjectListScreen`` reads ``field_values()`` and calls the
    storage. A folder picker below the name field chooses the containing
    folder (top level when none is picked), complementing drag'n'drop; the
    screen reads ``selected_folder_id()`` on Save. The short description is a
    ``DescriptionField`` whose height
    the user drags at the field's bottom edge; an adjusted height is
    persisted in QSettings and restored on the next start. All texts go
    through ``tr()`` and follow the active language.
    """

    def __init__(
        self, storage: Storage, settings: QSettings, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.settings = settings
        self.project_id: int | None = None
        """The edited project's id in edit mode, None in create mode."""
        self.folder_id: int | None = None
        """The target folder in create mode (None = top level)."""

        self.name_label = QLabel()
        self.folder_label = QLabel()
        self.template_label = QLabel()
        self.currency_label = QLabel()
        self.sponsor_label = QLabel()
        self.manager_label = QLabel()
        self.location_label = QLabel()
        for label in (
            self.name_label,
            self.folder_label,
            self.template_label,
            self.currency_label,
            self.sponsor_label,
            self.manager_label,
            self.location_label,
        ):
            label.setWordWrap(True)  # longer translations wrap, not clip
        self.name_input = QLineEdit()
        self.folder_combo = QComboBox()
        self.template_combo = QComboBox()
        self.currency_combo = QComboBox()
        self.sponsor_input = QLineEdit()
        self.manager_input = QLineEdit()
        self.location_input = QLineEdit()

        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.name_label, self.name_input)
        form.addRow(self.folder_label, self.folder_combo)
        form.addRow(self.template_label, self.template_combo)
        form.addRow(self.currency_label, self.currency_combo)
        form.addRow(self.sponsor_label, self.sponsor_input)
        form.addRow(self.manager_label, self.manager_input)
        form.addRow(self.location_label, self.location_input)

        self.description = DescriptionField(
            settings, DESCRIPTION_HEIGHT_SETTING_KEY, DEFAULT_DESCRIPTION_HEIGHT, self
        )
        # aliases kept for call sites and tests
        self.description_label = self.description.label
        self.description_edit = self.description.edit
        self.splitter = self.description.splitter

        layout = QVBoxLayout(self)
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(form_widget)
        layout.addWidget(self.description, 1)
        layout.addWidget(self.error_label)
        self.add_action_buttons(layout)

        self._load_templates()
        self._load_currencies()
        self._load_folders()
        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all texts of the panel."""
        self.name_label.setText(tr("Name"))
        self.folder_label.setText(tr("Folder"))
        self.template_label.setText(tr("CBS template"))
        self.currency_label.setText(tr("Currency"))
        self.sponsor_label.setText(tr("Sponsor"))
        self.manager_label.setText(tr("Project manager"))
        self.location_label.setText(tr("Location"))
        self.description_label.setText(tr("Short description"))
        self.name_input.setPlaceholderText(tr("Project name"))
        self.save_button.setText(tr("Save"))
        self.delete_button.setText(tr("Delete"))
        self.close_button.setToolTip(tr("Close"))
        if self.folder_combo.count():
            self.folder_combo.setItemText(0, tr(TOP_LEVEL_LABEL))

    def _load_templates(self) -> None:
        """Fill the template picker; the built-in template is the default."""
        templates = sorted(
            self.storage.list_templates(),
            key=lambda t: (not t.is_builtin, t.name, t.id or 0),
        )
        self.template_combo.clear()
        for template in templates:
            self.template_combo.addItem(template.name, userData=template.id)
        if self.template_combo.count():
            self.template_combo.setCurrentIndex(0)

    def selected_template_id(self) -> int | None:
        """The id of the picked template, or None when the picker is empty."""
        data = self.template_combo.currentData()
        return int(data) if data is not None else None

    def _load_currencies(self) -> None:
        """Fill the currency picker from the configured currencies."""
        fill_currency_combo(self.currency_combo, self.storage)

    def selected_currency_code(self) -> str | None:
        """The code of the picked currency, or None when the picker is empty."""
        return selected_currency_code(self.currency_combo)

    def _load_folders(self) -> None:
        """Fill the folder picker: top level first, then folders by hierarchy."""
        self.folder_combo.clear()
        self.folder_combo.addItem(tr(TOP_LEVEL_LABEL), userData=None)
        for folder, depth in _folder_picker_entries(self.storage.list_folders()):
            self.folder_combo.addItem(
                INDENT * depth + folder.name, userData=folder.id
            )

    def _select_folder(self, folder_id: int | None) -> None:
        """Preselect a folder in the picker; None selects the top-level entry."""
        for index in range(self.folder_combo.count()):
            if self.folder_combo.itemData(index) == folder_id:
                self.folder_combo.setCurrentIndex(index)
                return
        self.folder_combo.setCurrentIndex(0)

    def selected_folder_id(self) -> int | None:
        """The id of the picked folder, or None for the top-level entry."""
        data = self.folder_combo.currentData()
        return int(data) if data is not None else None

    def show_new(self, folder_id: int | None = None) -> None:
        """Switch to create mode: empty fields, built-in template, no Delete.

        ``folder_id`` is the target folder of the new project (None = top
        level); the folder picker preselects it and the owning screen reads
        ``selected_folder_id()`` on Save.
        """
        self.creating = True
        self.project_id = None
        self.folder_id = folder_id
        for field in (
            self.name_input,
            self.sponsor_input,
            self.manager_input,
            self.location_input,
            self.description_edit,
        ):
            field.clear()
        self._load_templates()
        self._load_currencies()
        self._load_folders()
        self._select_folder(folder_id)
        default = self.storage.default_currency_code()
        index = self.currency_combo.findData(default)
        if index >= 0:
            self.currency_combo.setCurrentIndex(index)
        self.delete_button.setVisible(False)
        self.set_error("")

    def show_project(self, project: Project) -> None:
        """Switch to edit mode and fill the fields with the project's data."""
        self.creating = False
        self.project_id = project.id
        self.folder_id = project.folder_id
        self.name_input.setText(project.name)
        self.sponsor_input.setText(project.sponsor)
        self.manager_input.setText(project.project_manager)
        self.location_input.setText(project.location)
        self.description_edit.setPlainText(project.description)
        self._load_templates()
        index = self.template_combo.findData(project.cbs_template_id)
        if index >= 0:
            self.template_combo.setCurrentIndex(index)
        self._load_currencies()
        index = self.currency_combo.findData(project.currency_code)
        if index >= 0:
            self.currency_combo.setCurrentIndex(index)
        self._load_folders()
        self._select_folder(project.folder_id)
        self.delete_button.setVisible(True)
        self.set_error("")

    def field_values(self) -> dict[str, object]:
        """The current field values, matching the storage method signatures."""
        return {
            "name": self.name_input.text(),
            "cbs_template_id": self.selected_template_id(),
            "sponsor": self.sponsor_input.text(),
            "project_manager": self.manager_input.text(),
            "location": self.location_input.text(),
            "description": self.description_edit.toPlainText(),
            "currency_code": self.selected_currency_code(),
        }


class FolderEditorPanel(EditorPanelBase):
    """Editable detail panel for a folder: name, short description, actions.

    Analogous to ``ProjectEditorPanel``: pure presentation and user input;
    the owning ``ProjectListScreen`` reads ``field_values()`` and calls the
    storage. Two modes: creating a folder inside a target parent
    (``show_new``) and editing an existing folder (``show_folder``). The
    short description is a ``DescriptionField`` whose height the user drags
    at the field's bottom edge; an adjusted height is persisted under
    ``folderPanel/descriptionHeight``. All texts go through ``tr()`` and
    follow the active language.
    """

    def __init__(
        self, storage: Storage, settings: QSettings, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.settings = settings
        self.folder_id: int | None = None
        """The edited folder's id in edit mode, None in create mode."""
        self.parent_id: int | None = None
        """The target parent folder in create mode (None = top level)."""

        self.name_label = QLabel()
        self.name_label.setWordWrap(True)  # longer translations wrap, not clip
        self.name_input = QLineEdit()

        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.name_label, self.name_input)

        self.description = DescriptionField(
            settings,
            FOLDER_DESCRIPTION_HEIGHT_SETTING_KEY,
            DEFAULT_FOLDER_DESCRIPTION_HEIGHT,
            self,
        )
        # aliases kept for call sites and tests
        self.description_label = self.description.label
        self.description_edit = self.description.edit
        self.splitter = self.description.splitter

        layout = QVBoxLayout(self)
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(form_widget)
        layout.addWidget(self.description, 1)
        layout.addWidget(self.error_label)
        self.add_action_buttons(layout)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all texts of the panel."""
        self.name_label.setText(tr("Name"))
        self.description_label.setText(tr("Short description"))
        self.name_input.setPlaceholderText(tr("Folder name"))
        self.save_button.setText(tr("Save"))
        self.delete_button.setText(tr("Delete"))
        self.close_button.setToolTip(tr("Close"))

    def show_new(self, parent_id: int | None = None) -> None:
        """Switch to create mode: empty fields, no Delete button."""
        self.creating = True
        self.folder_id = None
        self.parent_id = parent_id
        self.name_input.clear()
        self.description_edit.clear()
        self.delete_button.setVisible(False)
        self.set_error("")

    def show_folder(self, folder: Folder) -> None:
        """Switch to edit mode and fill the fields with the folder's data."""
        self.creating = False
        self.folder_id = folder.id
        self.parent_id = folder.parent_id
        self.name_input.setText(folder.name)
        self.description_edit.setPlainText(folder.description)
        self.delete_button.setVisible(True)
        self.set_error("")

    def field_values(self) -> dict[str, object]:
        """The current field values, matching the storage method signatures."""
        return {
            "name": self.name_input.text(),
            "description": self.description_edit.toPlainText(),
        }


class LineItemEditorPanel(EditorPanelBase):
    """Editable detail panel for a line item: CBS code, details, quantity, price, currency.

    Oriented at ``ProjectEditorPanel``: pure presentation and user input;
    the owning ``ProjectDetailScreen`` reads ``field_values()``, parses the
    numeric texts, and calls the storage. Two modes: creating a new line
    item (``show_new``) and editing an existing one (``show_item``). The
    CBS code picker lists the project template's entries with indented
    labels. All texts go through ``tr()`` and follow the active language.
    """

    def __init__(self, storage: Storage, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.storage = storage
        self.project: Project | None = None
        """The bound project; the currency picker defaults to its currency."""
        self.item_id: int | None = None
        """The edited line item's id in edit mode, None in create mode."""

        self.code_label = QLabel()
        self.details_label = QLabel()
        self.qty_label = QLabel()
        self.price_label = QLabel()
        self.currency_label = QLabel()
        self.total_local_label = QLabel()
        self.total_default_label = QLabel()
        for label in (
            self.code_label,
            self.details_label,
            self.qty_label,
            self.price_label,
            self.currency_label,
            self.total_local_label,
            self.total_default_label,
        ):
            label.setWordWrap(True)  # longer translations wrap, not clip
        self.code_combo = QComboBox()
        self.details_input = QLineEdit()
        self.qty_input = QLineEdit()
        self.price_input = QLineEdit()
        self.currency_combo = QComboBox()
        self.total_local_input = QLineEdit()
        self.total_local_input.setReadOnly(True)
        self.total_default_input = QLineEdit()
        self.total_default_input.setReadOnly(True)

        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.code_label, self.code_combo)
        form.addRow(self.details_label, self.details_input)
        form.addRow(self.qty_label, self.qty_input)
        form.addRow(self.price_label, self.price_input)
        form.addRow(self.currency_label, self.currency_combo)
        form.addRow(self.total_local_label, self.total_local_input)
        form.addRow(self.total_default_label, self.total_default_input)

        layout = QVBoxLayout(self)
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(form_widget)
        layout.addWidget(self.error_label)
        self.add_action_buttons(layout)
        layout.addStretch(1)

        self.qty_input.textChanged.connect(self.update_totals)
        self.price_input.textChanged.connect(self.update_totals)
        self.currency_combo.currentIndexChanged.connect(self.update_totals)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language to all texts of the panel."""
        self.code_label.setText(tr("CBS code"))
        self.details_label.setText(tr("Details"))
        self.qty_label.setText(tr("Qty"))
        self.price_label.setText(tr("Unit price"))
        self.currency_label.setText(tr("Currency"))
        self.total_local_label.setText(tr("Total in local currency"))
        self.total_default_label.setText(tr("Total"))
        self.save_button.setText(tr("Save"))
        self.delete_button.setText(tr("Delete"))
        self.close_button.setToolTip(tr("Close"))
        if self.project is not None:
            # the combo entries are translated entry labels: refill them
            selected = self.selected_code()
            self._load_codes(self.project)
            self._select_code(selected)

    def _load_codes(self, project: Project) -> None:
        """Fill the CBS code picker with the template's lowest-level entries."""
        template = self.storage.get_template(project.cbs_template_id)
        entries = self.storage.entries_for_template(template.id) if template else []
        leaves = leaf_entry_codes(entries)
        depths = entry_depths(entries)
        self.code_combo.clear()
        for entry in entries:
            if entry.code not in leaves:
                continue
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
        return str(data) if data is not None else ""

    def _select_code(self, code: str) -> None:
        """Select a code in the picker, adding it as an extra entry if missing.

        A legacy code outside the lowest-level picker stays selected so
        saving without reassignment fails validation with the leaf-rule
        error and prompts the user to pick a lowest-level entry.
        """
        index = self.code_combo.findData(code)
        if index < 0:
            template = (
                self.storage.get_template(self.project.cbs_template_id)
                if self.project is not None
                else None
            )
            entries = (
                self.storage.entries_for_template(template.id) if template else []
            )
            entry = next((e for e in entries if e.code == code), None)
            label = (
                localized_entry_label(template, entry)
                if entry is not None
                else code
            )
            self.code_combo.addItem(label, userData=code)
            index = self.code_combo.count() - 1
        self.code_combo.setCurrentIndex(index)

    def show_new(self, project: Project) -> None:
        """Switch to create mode: empty fields, first CBS code, no Delete."""
        self.project = project
        self.creating = True
        self.item_id = None
        self.details_input.clear()
        self.qty_input.clear()
        self.price_input.clear()
        self._load_codes(project)
        fill_currency_combo(self.currency_combo, self.storage)
        code = project.currency_code or self.storage.default_currency_code()
        index = self.currency_combo.findData(code)
        if index >= 0:
            self.currency_combo.setCurrentIndex(index)
        self.delete_button.setVisible(False)
        self.set_error("")
        self.update_totals()

    def show_item(self, project: Project, item: LineItem) -> None:
        """Switch to edit mode and fill the fields with the item's data.

        A legacy item whose code is not a lowest-level entry keeps that
        code as an extra picker entry, so it stays selected and saving
        without reassignment fails validation with the leaf-rule error.
        """
        self.project = project
        self.creating = False
        self.item_id = item.id
        self.details_input.setText(item.description)
        self.qty_input.setText(f"{item.quantity:g}")
        self.price_input.setText(format_amount(item.unit_price))
        self._load_codes(project)
        self._select_code(item.cbs_code)
        fill_currency_combo(self.currency_combo, self.storage)
        code = item.currency_code or project.currency_code
        index = self.currency_combo.findData(code)
        if index >= 0:
            self.currency_combo.setCurrentIndex(index)
        self.delete_button.setVisible(True)
        self.set_error("")
        self.update_totals()

    def update_totals(self) -> None:
        """Refresh the read-only total fields from qty, unit price, and currency.

        "Total in local currency" is qty x unit price formatted in the
        selected currency; "Total" converts that amount into the project's
        primary currency through the project's exchange-rate table (buy
        price for costs, sell price for credits) and formats it in that
        currency. Empty or invalid numeric input clears both fields.
        """
        if self.project is None:
            self.total_local_input.clear()
            self.total_default_input.clear()
            return
        try:
            quantity = parse_number(self.qty_input.text(), "quantity")
            unit_price = parse_number(self.price_input.text(), "unit price")
        except ValidationError:
            self.total_local_input.clear()
            self.total_default_input.clear()
            return
        amount = quantity * unit_price
        currency_code = (
            selected_currency_code(self.currency_combo) or self.project.currency_code
        )
        local_currency = (
            self.storage.get_currency(currency_code) if currency_code else None
        )
        self.total_local_input.setText(format_amount(amount, local_currency))
        default_amount = self.storage.convert_amount(
            self.project.id, currency_code, amount
        )
        default_currency = (
            self.storage.get_currency(self.project.currency_code)
            if self.project.currency_code
            else None
        )
        self.total_default_input.setText(format_amount(default_amount, default_currency))

    def field_values(self) -> dict[str, object]:
        """The raw field texts plus the selected CBS code.

        The numeric texts are parsed by the owning screen (controller
        coordination), not here.
        """
        return {
            "description": self.details_input.text(),
            "quantity": self.qty_input.text(),
            "unit_price": self.price_input.text(),
            "cbs_code": self.selected_code(),
            "currency_code": selected_currency_code(self.currency_combo),
        }
