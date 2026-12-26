"""Modal dialogs for pinke: projects, line items, and preferences.

The dialogs validate through the shared rules in ``pinke.validation`` and the
``Storage`` methods, keep themselves open with an error message on invalid
input, and expose their accept logic as plain methods (``create_project`` /
``add_line_item``) so tests can drive them without a modal event loop. All
visible texts go through ``pinke.i18n.tr()`` and follow the active language.
"""
from __future__ import annotations

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from pinke.cbs import INDENT, entry_depths, localized_entry_label
from pinke.i18n import LANGUAGE_SETTING_KEY, SYSTEM, language_choices, tr
from pinke.models import LineItem, Project, format_amount
from pinke.storage import Storage
from pinke.undo import DEFAULT_MAX_UNDO_STEPS, UNDO_STEPS_SETTING_KEY
from pinke.validation import ValidationError, parse_number


def _make_error_label() -> QLabel:
    """Red status line for validation errors inside a dialog."""
    label = QLabel("")
    label.setStyleSheet("color: red")
    return label


def _make_line_edit(hint: str) -> QLineEdit:
    """Single-line text input with a placeholder."""
    field = QLineEdit()
    field.setPlaceholderText(hint)
    return field


class ProjectDialog(QDialog):
    """Modal dialog for creating a project: name input and template picker."""

    def __init__(self, storage: Storage, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.storage = storage
        self.created_project: Project | None = None
        self.setWindowTitle(tr("Add project"))

        self.name_input = _make_line_edit(tr("Project name"))
        self.template_combo = QComboBox()
        self.error_label = _make_error_label()
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        form = QFormLayout()
        form.addRow(tr("Name"), self.name_input)
        form.addRow(tr("CBS template"), self.template_combo)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)

        self._load_templates()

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

    def create_project(self) -> Project | None:
        """Create the project from the dialog fields.

        Returns the new project, or None after showing the validation error
        in the dialog's error label.
        """
        try:
            project = self.storage.create_project(
                self.name_input.text(), self.selected_template_id()
            )
        except ValidationError as exc:
            self.error_label.setText(str(exc))
            return None
        self.error_label.setText("")
        return project

    def accept(self) -> None:
        """Close with Accept only when the project was created successfully."""
        project = self.create_project()
        if project is not None:
            self.created_project = project
            super().accept()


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
        self.error_label = _make_error_label()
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


class PreferencesDialog(QDialog):
    """Modal dialog for application preferences: language and undo depth.

    The language picker offers "System language" (the default), English,
    and German; the spin box sets the maximum number of undo steps (0
    disables the history). Accepting persists both choices to QSettings
    (``i18n/language`` and ``undo/max_steps``); the caller applies them to
    the running application.
    """

    def __init__(self, settings: QSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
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

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        form = QFormLayout()
        form.addRow(tr("Language"), self.language_combo)
        form.addRow(tr("Maximum undo steps"), self.undo_steps_spin)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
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
