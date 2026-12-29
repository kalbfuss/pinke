"""Detail panels for projects, folders, and line items: pure
presentation and user input next to their tables or trees.
"""
from __future__ import annotations
from PySide6.QtCore import QEvent, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)
from pinke.cbs import (
    CBS_ENTRY_TYPES,
    INDENT,
    CbsEntry,
    CbsTemplate,
    entry_depths,
    localized_entry_label,
    localized_entry_title,
    sort_entries_tree,
)
from pinke.i18n import format_timestamp, tr
from pinke.models import Folder, LineItem, Project, format_amount
from pinke.validation import ValidationError, parse_number
from pinke.uistyle import make_error_label
from pinke.storage import Storage
from pinke.ui_trees import ConfiguredTree, ReorderableTree, retranslate_tree
from pinke.ui_helpers import (
    DEFAULT_DESCRIPTION_HEIGHT,
    DEFAULT_FOLDER_DESCRIPTION_HEIGHT,
    DEFAULT_ITEM_NOTES_HEIGHT,
    DEFAULT_TEMPLATE_DESCRIPTION_HEIGHT,
    DESCRIPTION_HEIGHT_SETTING_KEY,
    DescriptionField,
    FOLDER_DESCRIPTION_HEIGHT_SETTING_KEY,
    ITEM_NOTES_HEIGHT_SETTING_KEY,
    TEMPLATE_DESCRIPTION_HEIGHT_SETTING_KEY,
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


def fill_unit_combo(combo: QComboBox, storage: Storage) -> None:
    """Fill a unit-of-measure picker: empty "no unit" entry, then "code (label)"."""
    combo.clear()
    combo.addItem("—", userData=None)
    for unit in storage.list_units():
        label = unit.code
        if unit.label:
            label = f"{unit.code} ({tr(unit.label)})"
        combo.addItem(label, userData=unit.code)


def selected_unit_code(combo: QComboBox) -> str:
    """The picked unit code; "" when the empty "no unit" entry is selected."""
    data = combo.currentData()
    return str(data) if data is not None else ""


TIMESTAMP_PLACEHOLDER = "—"
"""Shown in the read-only timestamp fields while the object is not stored yet."""


def timestamp_text(value) -> str:
    """The locale-formatted timestamp, or the placeholder dash when unset."""
    return format_timestamp(value) or TIMESTAMP_PLACEHOLDER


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
    """Rebuilt project detail view: the editable panel right of the project tree.

    Two modes: editing an existing project (``show_project``) and creating a
    new one (``show_new``). The panel is pure presentation and user input; the
    owning ``ProjectListScreen`` reads ``field_values()`` and calls the
    storage. Built top to bottom: the X close button in the top-right
    corner, the form (Name, Folder, CBS template, Currency, Sponsor, Project
    manager, Location, plus the read-only Created/Last modified timestamps),
    the push-mode ``DescriptionField`` for the short
    description (height dragged at its bottom edge, persisted, pushing the
    content below down), the Subprojects section, the Project phases section
    (each a label, a Pos./Name table, and an Add/Edit/Delete row), and last
    the Save/Delete buttons. All content lives in a vertical scroll area
    (horizontal scrollbar off), so a short view shows a vertical scrollbar
    instead of clipping elements. The panel's width is adjusted at its left
    edge and persisted by the owning screen's ``PanelWidthController``.
    Subproject/phase changes are kept as pending and stored only when the
    owning screen saves the panel. All texts go through ``tr()`` and follow
    the active language.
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
        self._pending_order: list[int] | None = None
        """Subproject ids in the drag'n'drop order, not yet stored."""
        self._pending_phase_order: list[int] | None = None
        """Phase ids in the drag'n'drop order, not yet stored."""
        self._shown_timestamps: tuple = (None, None)
        """The (created_at, last_modified) currently shown; reformatted on retranslate."""

        self._build_fields()
        self.description = DescriptionField(
            settings,
            DESCRIPTION_HEIGHT_SETTING_KEY,
            DEFAULT_DESCRIPTION_HEIGHT,
            self,
            push_down=True,
        )
        # aliases kept for call sites and tests
        self.description_label = self.description.label
        self.description_edit = self.description.edit
        self._build_sections()
        self._assemble_layout()
        self._load_templates()
        self._load_currencies()
        self._load_folders()
        self.retranslate()

    def _build_fields(self) -> None:
        """Create the seven labeled form fields in display order."""
        self.name_label = QLabel()
        self.folder_label = QLabel()
        self.template_label = QLabel()
        self.currency_label = QLabel()
        self.sponsor_label = QLabel()
        self.manager_label = QLabel()
        self.location_label = QLabel()
        self.created_label = QLabel()
        self.modified_label = QLabel()
        for label in (
            self.name_label,
            self.folder_label,
            self.template_label,
            self.currency_label,
            self.sponsor_label,
            self.manager_label,
            self.location_label,
            self.created_label,
            self.modified_label,
        ):
            label.setWordWrap(True)  # longer translations wrap, not clip
        self.name_input = QLineEdit()
        self.folder_combo = QComboBox()
        self.template_combo = QComboBox()
        self.currency_combo = QComboBox()
        self.sponsor_input = QLineEdit()
        self.manager_input = QLineEdit()
        self.location_input = QLineEdit()
        self.created_value = QLabel()
        self.modified_value = QLabel()
        for value in (self.created_value, self.modified_value):
            value.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
            value.setWordWrap(True)

    def _build_form(self) -> QWidget:
        """Assemble the form widget with the fields in display order."""
        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.name_label, self.name_input)
        form.addRow(self.folder_label, self.folder_combo)
        form.addRow(self.template_label, self.template_combo)
        form.addRow(self.currency_label, self.currency_combo)
        form.addRow(self.sponsor_label, self.sponsor_input)
        form.addRow(self.manager_label, self.manager_input)
        form.addRow(self.location_label, self.location_input)
        form.addRow(self.created_label, self.created_value)
        form.addRow(self.modified_label, self.modified_value)
        return form_widget

    def _make_list_tree(self) -> ReorderableTree:
        """A two-column reorderable table: "Pos." fits its content, "Name" stretches.

        The tree is height-capped so each section stays compact; overflow of
        the whole panel content is handled by the scroll area.
        """
        tree = ReorderableTree(["Pos.", "Name"], numeric_columns=(0,))
        header = tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        tree.setMinimumHeight(60)
        tree.setMaximumHeight(90)
        return tree

    def _make_button_row(
        self,
    ) -> tuple[QPushButton, QPushButton, QPushButton, QHBoxLayout]:
        """An Add/Edit/Delete button row with a trailing stretch."""
        add_button = QPushButton()
        edit_button = QPushButton()
        delete_button = QPushButton()
        buttons = QHBoxLayout()
        buttons.addWidget(add_button)
        buttons.addWidget(edit_button)
        buttons.addWidget(delete_button)
        buttons.addStretch(1)
        return add_button, edit_button, delete_button, buttons

    def _build_sections(self) -> None:
        """Create the subprojects and phases sections (label, table, buttons)."""
        self.subprojects_label = QLabel()
        self.subprojects_label.setWordWrap(True)
        self.subprojects_tree = self._make_list_tree()
        self.subprojects_tree.reordered.connect(self._on_subprojects_reordered)
        (
            self.add_subproject_button,
            self.edit_subproject_button,
            self.delete_subproject_button,
            self._subprojects_buttons,
        ) = self._make_button_row()

        self.phases_label = QLabel()
        self.phases_label.setWordWrap(True)
        self.phases_tree = self._make_list_tree()
        self.phases_tree.reordered.connect(self._on_phases_reordered)
        (
            self.add_phase_button,
            self.edit_phase_button,
            self.delete_phase_button,
            self._phases_buttons,
        ) = self._make_button_row()

    def _assemble_layout(self) -> None:
        """Place all content in a scroll area with explicit spacers.

        The scroll area shows a vertical scrollbar when the view's height is
        not sufficient for every element (horizontally the content always
        fits). The content layout uses spacing 0 with explicit spacers: the
        style-default gap between the description field's bottom edge (its
        drag grip) and the subprojects label, between each section label and
        its tree, and between the two sections, gaps around the form, the
        error label, and the action buttons, and a trailing stretch so spare
        space stays at the bottom.
        """
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # tab order stays on the fields
        self.content = QWidget()
        layout = QVBoxLayout(self.content)
        self.content_layout = layout  # the panel's content layout (used by tests)
        gap = layout.spacing()  # style default, re-added explicitly below
        layout.setSpacing(0)  # no implicit gaps; spacers mark the wanted ones
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addSpacing(gap)
        layout.addWidget(self._build_form())
        layout.addSpacing(gap)
        # the description field has a fixed, user-dragged height: growing it
        # pushes the sections below down instead of shrinking a buffer
        layout.addWidget(self.description)
        layout.addSpacing(gap)  # normal gap under the field's bottom edge (grip)
        layout.addWidget(self.subprojects_label)
        layout.addSpacing(gap)  # label -> tree, like description label -> edit
        layout.addWidget(self.subprojects_tree)
        layout.addLayout(self._subprojects_buttons)
        layout.addSpacing(gap)  # between the two sections
        layout.addWidget(self.phases_label)
        layout.addSpacing(gap)  # label -> tree
        layout.addWidget(self.phases_tree)
        layout.addLayout(self._phases_buttons)
        layout.addSpacing(gap)
        layout.addWidget(self.error_label)
        layout.addSpacing(gap)
        self.add_action_buttons(layout)
        layout.addStretch(1)  # spare space stays at the bottom
        self.scroll_area.setWidget(self.content)
        # setWidget re-enables auto-fill on the content widget, so turn it off
        # afterwards, on viewport and content: neither paints its own (darker)
        # Window color, the panel blends into the window like other plain widgets
        self.scroll_area.viewport().setAutoFillBackground(False)
        self.content.setAutoFillBackground(False)
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(self.scroll_area)

    def retranslate(self) -> None:
        """Re-apply the active language to all texts of the panel."""
        self.name_label.setText(tr("Name"))
        self.folder_label.setText(tr("Folder"))
        self.template_label.setText(tr("CBS template"))
        self.currency_label.setText(tr("Currency"))
        self.sponsor_label.setText(tr("Sponsor"))
        self.manager_label.setText(tr("Project manager"))
        self.location_label.setText(tr("Location"))
        self.created_label.setText(tr("Created"))
        self.modified_label.setText(tr("Last modified"))
        created, modified = self._shown_timestamps
        self.created_value.setText(timestamp_text(created))
        self.modified_value.setText(timestamp_text(modified))
        self.description_label.setText(tr("Short description"))
        self.subprojects_label.setText(tr("Subprojects"))
        retranslate_tree(self.subprojects_tree)
        self.add_subproject_button.setText(tr("Add"))
        self.edit_subproject_button.setText(tr("Edit"))
        self.delete_subproject_button.setText(tr("Delete"))
        self.phases_label.setText(tr("Project phases"))
        retranslate_tree(self.phases_tree)
        self.add_phase_button.setText(tr("Add"))
        self.edit_phase_button.setText(tr("Edit"))
        self.delete_phase_button.setText(tr("Delete"))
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
        self._set_subprojects_visible(False)
        self._set_phases_visible(False)
        self._shown_timestamps = (None, None)
        self.created_value.setText(TIMESTAMP_PLACEHOLDER)
        self.modified_value.setText(TIMESTAMP_PLACEHOLDER)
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
        self._shown_timestamps = (project.created_at, project.last_modified)
        self.created_value.setText(timestamp_text(project.created_at))
        self.modified_value.setText(timestamp_text(project.last_modified))
        self.delete_button.setVisible(True)
        self._set_subprojects_visible(True)
        self.refresh_subprojects()
        self._set_phases_visible(True)
        self.refresh_phases()
        self.set_error("")

    def _set_subprojects_visible(self, visible: bool) -> None:
        """Show or hide the whole subprojects section (label, tree, buttons)."""
        self.subprojects_label.setVisible(visible)
        self.subprojects_tree.setVisible(visible)
        self.add_subproject_button.setVisible(visible)
        self.edit_subproject_button.setVisible(visible)
        self.delete_subproject_button.setVisible(visible)
        if not visible:
            self.subprojects_tree.clear()
            self._pending_order = None

    def _on_subprojects_reordered(self) -> None:
        """Mark the dragged order as pending and renumber the visible rows.

        The stored positions change only on Save, but the list's numbers
        follow the dragged order immediately.
        """
        tree = self.subprojects_tree
        self._pending_order = []
        for index in range(tree.topLevelItemCount()):
            item = tree.topLevelItem(index)
            item.setText(0, f"{index + 1:02d}")
            self._pending_order.append(item.data(0, Qt.ItemDataRole.UserRole)[1])

    def pending_subproject_order(self) -> list[int] | None:
        """The dragged subproject order, or None when nothing was moved."""
        return self._pending_order

    def clear_pending_subproject_order(self) -> None:
        """Drop the pending order after it was stored."""
        self._pending_order = None

    def selected_subproject_id(self) -> int | None:
        """The id of the selected subproject row, or None."""
        item = self.subprojects_tree.currentItem()
        if item is None:
            return None
        return item.data(0, Qt.ItemDataRole.UserRole)[1]

    def refresh_subprojects(self) -> None:
        """Rebuild the subprojects tree from storage (numbered by position)."""
        self.subprojects_tree.clear()
        self._pending_order = None
        if self.project_id is None:
            return
        for subproject in self.storage.list_subprojects(self.project_id):
            row = QTreeWidgetItem()
            number = (
                f"{subproject.position + 1:02d}"
                if subproject.position is not None
                else ""
            )
            row.setText(0, number)
            row.setText(1, subproject.name)
            row.setData(0, Qt.ItemDataRole.UserRole, ("subproject", subproject.id))
            self.subprojects_tree.addTopLevelItem(row)

    def _set_phases_visible(self, visible: bool) -> None:
        """Show or hide the whole phases section (label, tree, buttons)."""
        self.phases_label.setVisible(visible)
        self.phases_tree.setVisible(visible)
        self.add_phase_button.setVisible(visible)
        self.edit_phase_button.setVisible(visible)
        self.delete_phase_button.setVisible(visible)
        if not visible:
            self.phases_tree.clear()
            self._pending_phase_order = None

    def _on_phases_reordered(self) -> None:
        """Mark the dragged order as pending and renumber the visible rows.

        The stored positions change only on Save, but the list's numbers
        follow the dragged order immediately.
        """
        tree = self.phases_tree
        self._pending_phase_order = []
        for index in range(tree.topLevelItemCount()):
            item = tree.topLevelItem(index)
            item.setText(0, f"{index + 1:02d}")
            self._pending_phase_order.append(item.data(0, Qt.ItemDataRole.UserRole)[1])

    def pending_phase_order(self) -> list[int] | None:
        """The dragged phase order, or None when nothing was moved."""
        return self._pending_phase_order

    def clear_pending_phase_order(self) -> None:
        """Drop the pending order after it was stored."""
        self._pending_phase_order = None

    def selected_phase_id(self) -> int | None:
        """The id of the selected phase row, or None."""
        item = self.phases_tree.currentItem()
        if item is None:
            return None
        return item.data(0, Qt.ItemDataRole.UserRole)[1]

    def refresh_phases(self) -> None:
        """Rebuild the phases tree from storage (numbered by position)."""
        self.phases_tree.clear()
        self._pending_phase_order = None
        if self.project_id is None:
            return
        for phase in self.storage.list_phases(self.project_id):
            row = QTreeWidgetItem()
            number = (
                f"{phase.position + 1:02d}"
                if phase.position is not None
                else ""
            )
            row.setText(0, number)
            row.setText(1, phase.name)
            row.setData(0, Qt.ItemDataRole.UserRole, ("phase", phase.id))
            self.phases_tree.addTopLevelItem(row)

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


class CbsTemplateEditorPanel(EditorPanelBase):
    """Editable detail panel for one CBS template: name, description, timestamps.

    Analogous to ``FolderEditorPanel``: pure presentation and user input; the
    owning ``CbsManagerScreen`` reads the fields and calls the storage. Two
    modes: creating a template (``show_new``) and editing an existing one
    (``show_template``). Besides the editable name and description, the panel
    shows the read-only Created/Last modified timestamps, locale-formatted.
    All texts go through ``tr()`` and follow the active language.
    """

    def __init__(
        self, storage: Storage, settings: QSettings, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.settings = settings
        self.template_id: int | None = None
        """The edited template's id in edit mode, None in create mode."""
        self.folder_id: int | None = None
        """The target folder in create mode; the template's folder in edit mode."""
        self._shown_timestamps: tuple = (None, None)
        """The (created_at, last_modified) currently shown; reformatted on retranslate."""

        self.name_label = QLabel()
        self.name_label.setWordWrap(True)  # longer translations wrap, not clip
        self.name_input = QLineEdit()
        self.created_label = QLabel()
        self.modified_label = QLabel()
        self.created_value = QLabel()
        self.modified_value = QLabel()
        for label in (self.created_label, self.modified_label):
            label.setWordWrap(True)
        for value in (self.created_value, self.modified_value):
            value.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
            value.setWordWrap(True)

        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.name_label, self.name_input)
        form.addRow(self.created_label, self.created_value)
        form.addRow(self.modified_label, self.modified_value)

        self.description = DescriptionField(
            settings,
            TEMPLATE_DESCRIPTION_HEIGHT_SETTING_KEY,
            DEFAULT_TEMPLATE_DESCRIPTION_HEIGHT,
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
        self.created_label.setText(tr("Created"))
        self.modified_label.setText(tr("Last modified"))
        created, modified = self._shown_timestamps
        self.created_value.setText(timestamp_text(created))
        self.modified_value.setText(timestamp_text(modified))
        self.description_label.setText(tr("Description"))
        self.name_input.setPlaceholderText(tr("Template name"))
        self.save_button.setText(tr("Save"))
        self.delete_button.setText(tr("Delete"))
        self.close_button.setToolTip(tr("Close"))

    def show_new(self, folder_id: int | None = None) -> None:
        """Switch to create mode: empty fields, no Delete button."""
        self.creating = True
        self.template_id = None
        self.folder_id = folder_id
        self.name_input.clear()
        self.description_edit.clear()
        self._shown_timestamps = (None, None)
        self.created_value.setText(TIMESTAMP_PLACEHOLDER)
        self.modified_value.setText(TIMESTAMP_PLACEHOLDER)
        self.delete_button.setVisible(False)
        self.set_error("")

    def show_template(self, template) -> None:
        """Switch to edit mode and fill the fields with the template's data."""
        self.creating = False
        self.template_id = template.id
        self.folder_id = template.folder_id
        self.name_input.setText(template.name)
        self.description_edit.setPlainText(template.description)
        self._shown_timestamps = (template.created_at, template.last_modified)
        self.created_value.setText(timestamp_text(template.created_at))
        self.modified_value.setText(timestamp_text(template.last_modified))
        self.delete_button.setVisible(True)
        self.set_error("")

    def field_values(self) -> dict[str, object]:
        """The current field values, matching the storage method signatures."""
        return {
            "name": self.name_input.text(),
            "description": self.description_edit.toPlainText(),
        }


class CbsEntryEditorPanel(EditorPanelBase):
    """Editable detail panel for one CBS entry and its optional cost type.

    Analogous to ``ProjectEditorPanel``/``LineItemEditorPanel``: pure
    presentation and user input; the owning ``CbsEntriesScreen`` reads the
    fields and calls the storage. Two modes: creating an entry
    (``show_new``) and editing an existing entry (``show_entry``). The
    parent combo lists "top level" plus all entries of the template; the
    type combo stores stable keys independently of its localized labels.
    All texts go through ``tr()`` and follow the active language.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.entry_id: int | None = None
        """The edited entry's id in edit mode, None in create mode."""
        self.parent_id: int | None = None
        """The chosen parent entry id in create mode (None = top level)."""
        self._template = None
        """The bound CBS template (for the localized title and seed wording)."""

        self.code_label = QLabel()
        self.code_label.setWordWrap(True)
        self.code_input = QLineEdit()
        self.desc_label = QLabel()
        self.desc_label.setWordWrap(True)
        self.desc_input = QLineEdit()
        self.parent_label = QLabel()
        self.parent_label.setWordWrap(True)
        self.parent_combo = QComboBox()
        self.type_label = QLabel()
        self.type_label.setWordWrap(True)
        self.type_combo = QComboBox()
        self.type_label.setBuddy(self.type_combo)

        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.code_label, self.code_input)
        form.addRow(self.desc_label, self.desc_input)
        form.addRow(self.parent_label, self.parent_combo)
        form.addRow(self.type_label, self.type_combo)

        layout = QVBoxLayout(self)
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addWidget(form_widget)
        layout.addWidget(self.error_label)
        layout.addStretch(1)
        self.add_action_buttons(layout)

        self.retranslate()

    def retranslate(self) -> None:
        """Re-apply the active language while preserving the selected type key."""
        current_type = self.selected_entry_type()
        self.code_label.setText(tr("Code"))
        self.desc_label.setText(tr("Description"))
        self.parent_label.setText(tr("Parent"))
        self.type_label.setText(tr("Type"))
        self.code_input.setPlaceholderText(tr("CBS code"))
        self.desc_input.setPlaceholderText(tr("Description"))
        self.type_combo.clear()
        self.type_combo.addItem("", userData=None)
        labels = {
            "direct": tr("Direct"),
            "indirect": tr("Indirect"),
            "reserves": tr("Reserves"),
        }
        for entry_type in CBS_ENTRY_TYPES:
            self.type_combo.addItem(labels[entry_type], userData=entry_type)
        self._select_entry_type(current_type)
        self.save_button.setText(tr("Save"))
        self.delete_button.setText(tr("Delete"))
        self.close_button.setToolTip(tr("Close"))

    def set_parent_choices(self, template, entries: list) -> None:
        """Fill the parent picker with "top level" plus all entries of the template."""
        current = self.parent_combo.currentData()
        self.parent_combo.clear()
        self.parent_combo.addItem(tr(TOP_LEVEL_LABEL), userData=None)
        for entry in entries:
            self.parent_combo.addItem(
                localized_entry_label(template, entry), userData=entry.id
            )
        index = 0
        for i in range(self.parent_combo.count()):
            if self.parent_combo.itemData(i) == current:
                index = i
                break
        self.parent_combo.setCurrentIndex(index)

    def selected_parent_id(self) -> int | None:
        """The id of the picked parent entry, or None for top level."""
        data = self.parent_combo.currentData()
        return int(data) if data is not None else None

    def selected_entry_type(self) -> str | None:
        """Return the picked stable type key, or None for the blank choice."""
        data = self.type_combo.currentData()
        return data if isinstance(data, str) else None

    def _select_entry_type(self, entry_type: str | None) -> None:
        """Select the combo row for a stable key, defaulting to unassigned."""
        index = 0
        for i in range(self.type_combo.count()):
            if self.type_combo.itemData(i) == entry_type:
                index = i
                break
        self.type_combo.setCurrentIndex(index)

    def _select_parent(self, parent_id: int | None) -> None:
        """Select the combo row whose entry id is ``parent_id`` (top level for None)."""
        for i in range(self.parent_combo.count()):
            if self.parent_combo.itemData(i) == parent_id:
                self.parent_combo.setCurrentIndex(i)
                break

    def show_new(self, template, entries: list, parent_id: int | None = None) -> None:
        """Switch to create mode: empty fields, target parent preselected, no Delete."""
        self.creating = True
        self.entry_id = None
        self.parent_id = parent_id
        self._template = template
        self.code_input.clear()
        self.desc_input.clear()
        self.set_parent_choices(template, entries)
        self._select_parent(parent_id)
        self._select_entry_type(None)
        self.delete_button.setVisible(False)
        self.set_error("")

    def show_entry(self, template, entries: list, entry) -> None:
        """Switch to edit mode and fill the fields with the entry's data.

        The description field shows the entry's title in the active language
        (``localized_entry_title``), the same text as the tree's Description
        cell — not the raw stored wording.
        """
        self.creating = False
        self.entry_id = entry.id
        self.parent_id = entry.parent_id
        self._template = template
        self.code_input.setText(entry.code)
        self.desc_input.setText(localized_entry_title(template, entry))
        self.set_parent_choices(template, entries)
        self._select_parent(entry.parent_id)
        self._select_entry_type(entry.entry_type)
        self.delete_button.setVisible(True)
        self.set_error("")

    def edited_description(self) -> str:
        """The description to store when saving.

        When the field still shows the localized title of the stored
        description (the user changed only code or parent), the stored wording
        is kept — a translation must not overwrite the seed title of a
        built-in entry (the ``pinke-bkp`` msgids are the German titles).
        Otherwise the entered text is stored.
        """
        text = self.desc_input.text()
        if (
            not self.creating
            and self._template is not None
            and self._template.is_builtin
            and self.entry_id is not None
        ):
            original = self._template.entry_by_id(self.entry_id)
            if original is not None and text == localized_entry_title(self._template, original):
                return original.description
        return text


class CbsCodeCombo(QComboBox):
    """CBS code picker with a search filter and level-by-level drill-down.

    ``set_entries()`` loads the project template's entries. The dropdown
    popup carries a search field at its top edge (installed by
    ``_install_popup_search()`` on every ``showPopup()``, cleared and focused
    on open). Without search text the model shows one level of the
    template: the first level when the dropdown opens, otherwise the
    children of the last activated entry. Activating an entry with children
    drills into the next level and keeps the dropdown open; activating a
    lowest-level entry selects its code. ``set_search_text()`` filters the
    candidate lowest-level entries by code and description (an entry also
    matches when one of its ancestors matches). The selected code
    (``current_code()``) is tracked separately from the model rows; the
    field displays it via a read-only line edit (the combo is editable, so
    the display text is independent of the shown level), and repopulating
    the level view never blanks the field. The dropdown's height follows the
    listed entries but is capped at the application window's bounds
    (``_fit_popup_to_window()``).
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        # editable so the field text is independent of the model rows, but
        # read-only: picking happens in the dropdown (drill-down or search)
        self.setEditable(True)
        self.lineEdit().setReadOnly(True)
        self._template: CbsTemplate | None = None
        self._entries: list[CbsEntry] = []
        self._by_id: dict[int, CbsEntry] = {}
        self._children: dict[int | None, list[CbsEntry]] = {}
        self._leaf_ids: set[int] = set()
        self._depths: dict[int, int] = {}
        self._rows: list[CbsEntry] = []
        """The entry behind each model row."""
        self._level: int | None = None  # parent entry id; None = first level
        self._search = ""
        self._current_code: str | None = None
        self._popup_search: QLineEdit | None = None
        self.activated.connect(self._on_activated)

    def set_entries(
        self, template: CbsTemplate | None, entries: list[CbsEntry]
    ) -> None:
        """Load the template's entries and show the first level."""
        self._template = template
        self._entries = list(entries)
        self._by_id = {
            entry.id: entry for entry in self._entries if entry.id is not None
        }
        self._children = {}
        for entry in sort_entries_tree(self._entries):
            parent = entry.parent_id if entry.parent_id in self._by_id else None
            self._children.setdefault(parent, []).append(entry)
        parent_ids = {
            entry.parent_id for entry in self._entries if entry.parent_id is not None
        }
        self._leaf_ids = {
            entry.id
            for entry in self._entries
            if entry.id is not None and entry.id not in parent_ids
        }
        self._depths = entry_depths(self._entries)
        self._level = None
        self._current_code = None
        if self._popup_search is not None:
            self._popup_search.setPlaceholderText(tr("Search CBS codes"))
        self._populate()

    def set_search_text(self, text: str) -> None:
        """Filter the candidate lowest-level entries by code/description."""
        self._search = text.strip()
        self._populate()

    def current_code(self) -> str | None:
        """The selected CBS code, independent of the currently shown level."""
        return self._current_code

    def set_current_code(self, code: str) -> None:
        """Select a code; the field displays it even outside the shown level."""
        self._current_code = code or None
        self.setCurrentIndex(self.findData(code) if code else -1)
        self.lineEdit().setText(self._display_text())

    def _display_text(self) -> str:
        """The field text of the selected code (its label, or the raw code)."""
        if not self._current_code:
            return ""
        entry = next(
            (e for e in self._entries if e.code == self._current_code), None
        )
        return self._label(entry) if entry is not None else self._current_code

    def showPopup(self) -> None:
        """Open the dropdown: first level shown, search field on top, empty."""
        self._level = None
        self._search = ""
        self._populate()
        self._open_popup()

    def _open_popup(self) -> None:
        """Show the popup, install the search field, and cap it at the window."""
        super().showPopup()
        self._install_popup_search()
        self._fit_popup_to_window()

    def _fit_popup_to_window(self) -> None:
        """Size the dropdown to its content, capped at the main window's bounds.

        The desired height is the search field plus one row per listed
        entry plus the popup's margins and frame; the popup is nudged back
        inside the window when it opened past the top edge, and its height
        is capped at the space left up to the window's bottom edge.
        """
        container = self.view().parentWidget()
        if container is None or not container.isVisible():
            return
        win = self.window()
        win_top = win.mapToGlobal(win.rect().topLeft()).y()
        win_bottom = win_top + win.height()
        popup_top = container.mapToGlobal(container.rect().topLeft()).y()
        if popup_top < win_top:
            container.move(container.x(), win_top)
            popup_top = win_top
        available = max(win_bottom - popup_top, 1)
        layout = container.layout()
        margins = layout.contentsMargins() if layout is not None else None
        extra = container.frameWidth() * 2
        if margins is not None:
            extra += margins.top() + margins.bottom()
        if self._popup_search is not None and layout is not None:
            extra += self._popup_search.height() + layout.spacing()
        row_height = self.view().sizeHintForRow(0) if self.count() else 0
        desired = extra + row_height * self.count()
        container.resize(container.width(), min(desired, available))

    def hidePopup(self) -> None:
        """Close the dropdown; the next open starts at the first level again."""
        super().hidePopup()
        if self._popup_search is not None:
            self._popup_search.clear()

    def popup_search(self) -> QLineEdit | None:
        """The search field installed at the top of the dropdown popup."""
        return self._popup_search

    def _install_popup_search(self) -> None:
        """Insert the search field at the top edge of the popup, above the list.

        The popup container is created lazily by Qt on the first
        ``showPopup()``; afterwards ``view().parentWidget()`` is that
        container. The field is created once, moved to layout index 0,
        cleared and focused so each open starts with an empty search at the
        first level.
        """
        container = self.view().parentWidget()
        if container is None:
            return
        if self._popup_search is None or self._popup_search.parent() is not container:
            self._popup_search = QLineEdit(container)
            self._popup_search.setPlaceholderText(tr("Search CBS codes"))
            layout = container.layout()
            if layout is not None:
                layout.insertWidget(0, self._popup_search)
            self._popup_search.textChanged.connect(self.set_search_text)
        self._popup_search.clear()
        self._popup_search.setFocus()

    def _on_activated(self, index: int) -> None:
        """Drill into the activated entry's children, or select a leaf code."""
        if not (0 <= index < len(self._rows)):
            return
        entry = self._rows[index]
        if entry.id in self._children:
            # has children: open the next level; a parent is not a selectable code
            self._level = entry.id
            self._populate()
            self._open_popup()  # reopen at the new level, capped at the window
        else:
            # lowest-level entry: select its code and show it in the field
            self._current_code = entry.code
            self.lineEdit().setText(self._label(entry))

    def _populate(self) -> None:
        """Rebuild the model for the current search text or level."""
        self.clear()
        self._rows = []
        if self._search:
            shown = [
                entry
                for entry in self._entries
                if entry.id in self._leaf_ids and self._matches(entry)
            ]
        else:
            shown = self._children.get(self._level, [])
        self.setMaxVisibleItems(max(1, len(shown)))  # height follows the content
        for entry in shown:
            self.addItem(
                INDENT * self._depths.get(entry.id, 0) + self._label(entry),
                userData=entry.code,
            )
            self._rows.append(entry)
        if self._current_code:
            self.setCurrentIndex(self.findData(self._current_code))
        else:
            self.setCurrentIndex(-1)
        self.lineEdit().setText(self._display_text())
        container = self.view().parentWidget()
        if container is not None and container.isVisible():
            self._fit_popup_to_window()  # rows changed while open: re-cap

    def _label(self, entry: CbsEntry) -> str:
        """The display text of an entry (code plus localized title)."""
        if self._template is None:
            return entry.code
        return localized_entry_label(self._template, entry)

    def _matches(self, entry: CbsEntry) -> bool:
        """Whether the entry's or an ancestor's code/description contains the search."""
        needle = self._search.lower()
        current: CbsEntry | None = entry
        while current is not None:
            title = (
                localized_entry_title(self._template, current)
                if self._template is not None
                else current.description
            )
            if needle in current.code.lower() or needle in title.lower():
                return True
            current = (
                self._by_id.get(current.parent_id)
                if current.parent_id is not None
                else None
            )
        return False


class _ComboDelegate(QStyledItemDelegate):
    """Cell editor offering a fixed list of ``(text, userData)`` choices."""

    def __init__(self, choices: list[tuple[str, object]] | None = None, parent=None) -> None:
        super().__init__(parent)
        self.choices: list[tuple[str, object]] = choices or []

    def set_choices(self, choices: list[tuple[str, object]]) -> None:
        """Replace the offered choices (e.g. when the bound project changes)."""
        self.choices = choices

    def createEditor(self, parent, option, index):
        """A combo box with the delegate's choices."""
        combo = QComboBox(parent)
        for text, data in self.choices:
            combo.addItem(text, userData=data)
        return combo

    def setEditorData(self, editor, index) -> None:
        """Select the cell's current userData in the combo."""
        data = index.data(Qt.ItemDataRole.UserRole)
        found = editor.findData(data)
        editor.setCurrentIndex(found if found >= 0 else 0)

    def setModelData(self, editor, model, index) -> None:
        """Store the chosen id (UserRole) and text (DisplayRole) in the cell.

        UserRole is written first: a DisplayRole write can trigger the
        table's itemChanged handler, and a re-entrant model change must not
        clobber the pending second write.
        """
        model.setData(index, editor.currentData(), Qt.ItemDataRole.UserRole)
        model.setData(index, editor.currentText(), Qt.ItemDataRole.DisplayRole)


class _CostColumnDelegate(QStyledItemDelegate):
    """Displays direct-cost cells with their currency, without changing the edit value.

    In direct-cost mode (no unit of measure) the quantity column holds the cost
    in the item's currency; the painted text appends the currency. The model
    keeps the raw number in DisplayRole and EditRole, so editing still works
    on the plain number.
    """

    def __init__(self, panel, parent=None) -> None:
        super().__init__(parent)
        self._panel = panel

    def displayText(self, value, locale) -> str:
        """The cost formatted with the item's currency in direct-cost mode, else raw."""
        panel = self._panel
        if panel.project is not None and not panel.use_unit_checkbox.isChecked():
            try:
                amount = parse_number(str(value), "cost")
            except ValidationError:
                return str(value)
            currency = panel._local_currency()
            if currency is not None:
                return format_amount(amount, currency)
        return str(value)


class LineItemEditorPanel(EditorPanelBase):
    """Editable detail panel for a line item: CBS code, description, the
    "Use unit of measure" checkbox with the unit-of-measure picker, unit
    price, currency, the phase/subproject allocation table, and notes.

    When the checkbox is unchecked, the unit-of-measure picker and the unit
    price field are disabled (grayed out) and the allocation table's
    quantity column becomes a direct cost-in-local-currency input.

    Oriented at ``ProjectEditorPanel``: pure presentation and user input;
    the owning ``ProjectDetailScreen`` reads ``field_values()`` and
    ``allocations()``, parses the numeric texts, and calls the storage. Two
    modes: creating a new line item (``show_new``) and editing an existing
    one (``show_item``). The CBS code picker (``CbsCodeCombo``) opens a dropdown
    with a search field at its top edge and drills down the template's
    levels. The allocation table distributes the item's quantity over
    phase/subproject combinations: its "Project phase" and "Subproject"
    cells are combo boxes limited to the project's configured entries,
    "Quantity" is a user-entered number, and a new empty row is appended
    automatically when the last row is filled. The "Total in local
    currency" and "Total" columns are computed (quantity x unit price, and
    the conversion into the project's primary currency), read-only, and
    shown with a distinct background color; the last table row holds the
    read-only grand totals in both currencies, and the table height follows
    the row count. The table sits below the "Notes" ``DescriptionField`` with
    the panel's normal gap (the field is push mode like the project panel's
    short description: a drag grip at its bottom edge sets its fixed,
    persisted height, pushing the table down when enlarged); the panel
    layout uses spacing 0 with explicit spacers where a gap is wanted. All
    texts go through ``tr()`` and follow the active language.
    """

    PHASE_COL = 0
    """Allocation table column of the project phase."""
    SUBPROJECT_COL = 1
    """Allocation table column of the subproject."""
    QUANTITY_COL = 2
    """Allocation table column of the quantity."""
    TOTAL_LOCAL_COL = 3
    """Allocation table column of the computed total in local currency."""
    TOTAL_DEFAULT_COL = 4
    """Allocation table column of the computed total in the project currency."""

    def __init__(
        self, storage: Storage, settings: QSettings, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.storage = storage
        self.settings = settings
        self.project: Project | None = None
        """The bound project; the currency picker defaults to its currency."""
        self.item_id: int | None = None
        """The edited line item's id in edit mode, None in create mode."""
        self._filling = False
        """True while the table is filled programmatically (no change handling)."""
        self._append_pending = False
        """True while a deferred empty-row append is scheduled."""

        self.code_label = QLabel()
        self.description_label = QLabel()
        self.unit_label = QLabel()
        self.price_label = QLabel()
        self.currency_label = QLabel()
        for label in (
            self.code_label,
            self.description_label,
            self.unit_label,
            self.price_label,
            self.currency_label,
        ):
            label.setWordWrap(True)  # longer translations wrap, not clip
        self.code_combo = CbsCodeCombo()
        self.description_input = QLineEdit()
        self.use_unit_checkbox = QCheckBox()
        self.use_unit_checkbox.setChecked(True)  # new items use the unit of measure
        self.unit_combo = QComboBox()
        self.price_input = QLineEdit()
        self.currency_combo = QComboBox()

        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.addRow(self.code_label, self.code_combo)
        form.addRow(self.description_label, self.description_input)
        form.addRow(self.use_unit_checkbox)  # above the unit of measure row
        form.addRow(self.unit_label, self.unit_combo)
        form.addRow(self.price_label, self.price_input)
        form.addRow(self.currency_label, self.currency_combo)

        # the allocation table: phase and subproject cells are combo boxes,
        # quantity is a plain editable cell, the two totals are read-only
        # and color-distinguished
        self.alloc_table = QTableWidget(0, 5)
        self.alloc_table.verticalHeader().setVisible(False)
        self.alloc_table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        header = self.alloc_table.horizontalHeader()
        for col in (self.PHASE_COL, self.SUBPROJECT_COL, self.QUANTITY_COL):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
        for col in (self.TOTAL_LOCAL_COL, self.TOTAL_DEFAULT_COL):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Stretch)
        self.alloc_table.setColumnWidth(self.PHASE_COL, 150)
        self.alloc_table.setColumnWidth(self.SUBPROJECT_COL, 150)
        self.alloc_table.setColumnWidth(self.QUANTITY_COL, 90)
        self._phase_delegate = _ComboDelegate()
        self._subproject_delegate = _ComboDelegate()
        self._cost_delegate = _CostColumnDelegate(self)
        self.alloc_table.setItemDelegateForColumn(self.PHASE_COL, self._phase_delegate)
        self.alloc_table.setItemDelegateForColumn(
            self.SUBPROJECT_COL, self._subproject_delegate
        )
        self.alloc_table.setItemDelegateForColumn(self.QUANTITY_COL, self._cost_delegate)
        # a single click opens the combo editor of a phase/subproject cell
        self.alloc_table.viewport().installEventFilter(self)

        self.notes = DescriptionField(
            settings,
            ITEM_NOTES_HEIGHT_SETTING_KEY,
            DEFAULT_ITEM_NOTES_HEIGHT,
            self,
            push_down=True,
        )
        # aliases kept for call sites and tests
        self.notes_label = self.notes.label
        self.notes_edit = self.notes.edit

        layout = QVBoxLayout(self)
        gap = layout.spacing()  # style default, re-added explicitly below
        layout.setSpacing(0)  # no implicit gaps; spacers mark the wanted ones
        layout.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addSpacing(gap)
        layout.addWidget(form_widget)
        layout.addSpacing(gap)
        layout.addWidget(self.notes)
        layout.addSpacing(gap)  # normal gap under the field's bottom edge (grip)
        layout.addWidget(self.alloc_table)
        layout.addSpacing(gap)
        layout.addWidget(self.error_label)
        layout.addSpacing(gap)
        self.add_action_buttons(layout)
        layout.addStretch(1)

        self.alloc_table.itemChanged.connect(self._on_alloc_changed)
        self.price_input.textChanged.connect(self.update_totals)
        self.currency_combo.currentIndexChanged.connect(self.update_totals)
        self.use_unit_checkbox.toggled.connect(self._on_use_unit_toggled)

        self.retranslate()

    def _apply_header_alignment(self) -> None:
        """Phase/subproject headers left-aligned, the numeric ones right-aligned."""
        left = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        for col in (self.PHASE_COL, self.SUBPROJECT_COL):
            self.alloc_table.horizontalHeaderItem(col).setTextAlignment(left)
        for col in (self.QUANTITY_COL, self.TOTAL_LOCAL_COL, self.TOTAL_DEFAULT_COL):
            self.alloc_table.horizontalHeaderItem(col).setTextAlignment(right)

    def eventFilter(self, watched, event) -> bool:
        """Open the combo editor of a phase/subproject data cell on a single click."""
        if (
            watched is self.alloc_table.viewport()
            and event.type() == QEvent.Type.MouseButtonRelease
            and event.button() == Qt.MouseButton.LeftButton
        ):
            index = self.alloc_table.indexAt(event.position().toPoint())
            if (
                index.isValid()
                and index.row() < self.alloc_table.rowCount() - 1  # not the totals row
                and index.column() in (self.PHASE_COL, self.SUBPROJECT_COL)
            ):
                self.alloc_table.editItem(
                    self.alloc_table.item(index.row(), index.column())
                )
                return True
        return super().eventFilter(watched, event)

    def _apply_alloc_headers(self) -> None:
        """Set the allocation table's header labels and total-column visibility.

        The quantity/cost column is headed "Quantity" when the unit of measure
        is used, "Total" when direct costs are entered in the project's
        currency, and "Local total" when direct costs are entered in a foreign
        currency.
        The local-total column is hidden for direct costs (no unit of measure)
        and labeled "Total" when the item's currency is the project's
        currency; the project-currency "Total" column is shown only when the
        currencies differ. Otherwise the local column is labeled "Local total".
        """
        use_unit = self.use_unit_checkbox.isChecked()
        same_currency = self._uses_project_currency()
        if use_unit:
            qty_header = tr("Quantity")
        elif same_currency:
            qty_header = tr("Total")
        else:
            qty_header = tr("Local total")
        local_header = tr("Total") if same_currency else tr("Local total")
        self.alloc_table.setHorizontalHeaderLabels(
            [
                tr("Project phase"),
                tr("Subproject"),
                qty_header,
                local_header,
                tr("Total"),
            ]
        )
        self._apply_header_alignment()
        self.alloc_table.setColumnHidden(self.TOTAL_LOCAL_COL, not use_unit)
        self.alloc_table.setColumnHidden(self.TOTAL_DEFAULT_COL, same_currency)

    def _uses_project_currency(self) -> bool:
        """Whether the panel's selected currency is the project's primary currency."""
        if self.project is None:
            return False
        currency_code = selected_currency_code(self.currency_combo) or (
            self.project.currency_code
        )
        project_currency = self.project.currency_code or self.storage.default_currency_code()
        return currency_code == project_currency

    def _local_currency(self):
        """The Currency object of the panel's selected (item) currency, or None."""
        code = selected_currency_code(self.currency_combo)
        if not code and self.project is not None:
            code = self.project.currency_code
        return self.storage.get_currency(code) if code else None

    def _on_use_unit_toggled(self, checked: bool) -> None:
        """Lock or unlock the unit of measure and unit price fields.

        When the use of the unit of measure is deactivated, the "Unit of
        measure" combobox and the "Unit price" field are grayed out and not
        editable, the allocation table's quantity column becomes a direct
        cost-in-local-currency input, and the totals are recomputed.
        """
        self.unit_combo.setEnabled(checked)
        self.price_input.setEnabled(checked)
        self._apply_alloc_headers()
        self.update_totals()

    def retranslate(self) -> None:
        """Re-apply the active language to all texts of the panel."""
        self.code_label.setText(tr("CBS code"))
        self.description_label.setText(tr("Description"))
        self.use_unit_checkbox.setText(tr("Use unit of measure"))
        self.unit_label.setText(tr("Unit of measure"))
        self.price_label.setText(tr("Unit price"))
        self.currency_label.setText(tr("Currency"))
        self._apply_alloc_headers()
        rows = self.alloc_table.rowCount()
        if rows:  # re-label the grand-total row (last row)
            label_cell = self.alloc_table.item(rows - 1, self.PHASE_COL)
            if label_cell is not None:
                label_cell.setText(tr("Grand total"))
        self.notes_label.setText(tr("Notes"))
        self.save_button.setText(tr("Save"))
        self.delete_button.setText(tr("Delete"))
        self.close_button.setToolTip(tr("Close"))
        # the unit entries carry translated labels: refill them
        selected_unit = selected_unit_code(self.unit_combo)
        fill_unit_combo(self.unit_combo, self.storage)
        self._select_unit(selected_unit)
        if self.project is not None:
            # the combo entries are translated entry labels: refill them
            selected = self.selected_code()
            self._load_codes(self.project)
            self._select_code(selected)

    def _load_codes(self, project: Project) -> list:
        """Load the template's entries into the CBS code picker (first level shown)."""
        template = self.storage.get_template(project.cbs_template_id)
        entries = self.storage.entries_for_template(template.id) if template else []
        self.code_combo.set_entries(template, entries)
        return entries

    def selected_code(self) -> str:
        """The selected CBS code, or "" when nothing is selected."""
        return self.code_combo.current_code() or ""

    def _select_code(self, code: str) -> None:
        """Select a code in the picker, even when it is not in the shown level.

        A legacy code outside the lowest-level entries stays selected so
        saving without reassignment fails validation with the leaf-rule
        error and prompts the user to pick a lowest-level entry.
        """
        self.code_combo.set_current_code(code)

    def _select_unit(self, code: str | None) -> None:
        """Select a unit code in the picker; the empty entry when None or unknown."""
        index = self.unit_combo.findData(code) if code else -1
        self.unit_combo.setCurrentIndex(index if index >= 0 else 0)

    def _set_alloc_choices(self, project: Project) -> None:
        """Fill the phase/subproject combo delegates with the project's entries."""
        phases = self.storage.list_phases(project.id)
        subprojects = self.storage.list_subprojects(project.id)
        self._phase_delegate.set_choices(
            [("—", None)] + [(phase.name, phase.id) for phase in phases]
        )
        self._subproject_delegate.set_choices(
            [("—", None)] + [(sub.name, sub.id) for sub in subprojects]
        )

    def _choice_name(self, choices: list[tuple[str, object]], data: object) -> str:
        """The display text of a choice, or "—" for the empty entry."""
        for text, value in choices:
            if value == data:
                return text
        return "—"

    def _fill_row_cells(
        self,
        row: int,
        phase_id: int | None = None,
        subproject_id: int | None = None,
        quantity: str = "",
    ) -> None:
        """Insert one data row at ``row``; phase/subproject left, numbers right.

        The total cells are read-only and colored.
        """
        left = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        self.alloc_table.insertRow(row)
        phase_item = QTableWidgetItem()
        phase_item.setText(self._choice_name(self._phase_delegate.choices, phase_id))
        phase_item.setData(Qt.ItemDataRole.UserRole, phase_id)
        phase_item.setTextAlignment(left)
        sub_item = QTableWidgetItem()
        sub_item.setText(self._choice_name(self._subproject_delegate.choices, subproject_id))
        sub_item.setData(Qt.ItemDataRole.UserRole, subproject_id)
        sub_item.setTextAlignment(left)
        qty_item = QTableWidgetItem(quantity)
        qty_item.setTextAlignment(right)
        total_local_item = self._computed_cell()
        total_local_item.setTextAlignment(right)
        total_default_item = self._computed_cell()
        total_default_item.setTextAlignment(right)
        for col, cell in (
            (self.PHASE_COL, phase_item),
            (self.SUBPROJECT_COL, sub_item),
            (self.QUANTITY_COL, qty_item),
            (self.TOTAL_LOCAL_COL, total_local_item),
            (self.TOTAL_DEFAULT_COL, total_default_item),
        ):
            self.alloc_table.setItem(row, col, cell)

    def _append_data_row(
        self,
        phase_id: int | None = None,
        subproject_id: int | None = None,
        quantity: str = "",
    ) -> None:
        """Append one data row at the end (used while filling, before the totals row)."""
        self._fill_row_cells(self.alloc_table.rowCount(), phase_id, subproject_id, quantity)

    def _insert_empty_row_before_totals(self) -> None:
        """Insert a new empty data row before the last (grand-total) row."""
        self._fill_row_cells(self.alloc_table.rowCount() - 1)

    def _add_totals_row(self) -> None:
        """Append the read-only grand-total row as the table's last row."""
        left = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        row = self.alloc_table.rowCount()
        self.alloc_table.insertRow(row)
        label_cell = self._computed_cell()
        label_cell.setText(tr("Grand total"))
        label_cell.setTextAlignment(left)
        sub_cell = self._computed_cell()
        sub_cell.setTextAlignment(left)
        qty_cell = self._computed_cell()
        qty_cell.setTextAlignment(right)
        total_local_cell = self._computed_cell()
        total_local_cell.setTextAlignment(right)
        total_default_cell = self._computed_cell()
        total_default_cell.setTextAlignment(right)
        for col, cell in (
            (self.PHASE_COL, label_cell),
            (self.SUBPROJECT_COL, sub_cell),
            (self.QUANTITY_COL, qty_cell),
            (self.TOTAL_LOCAL_COL, total_local_cell),
            (self.TOTAL_DEFAULT_COL, total_default_cell),
        ):
            self.alloc_table.setItem(row, col, cell)

    def _computed_cell(self) -> QTableWidgetItem:
        """A read-only table cell with a distinct (Window) background color."""
        cell = QTableWidgetItem()
        cell.setFlags(
            Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        )
        cell.setBackground(self.palette().color(QPalette.ColorRole.Window))
        return cell

    def _row_filled(self, row: int) -> bool:
        """True when the row has any user content (phase, subproject, quantity)."""
        for col in (self.PHASE_COL, self.SUBPROJECT_COL, self.QUANTITY_COL):
            item = self.alloc_table.item(row, col)
            if item is not None and (
                item.text().strip() not in ("", "—")
                or (col != self.QUANTITY_COL and item.data(Qt.ItemDataRole.UserRole) is not None)
            ):
                return True
        return False

    def _on_alloc_changed(self, item: QTableWidgetItem) -> None:
        """Append a new empty row when the last row was filled; recompute totals.

        The append is deferred to the next event-loop pass: inserting a row
        re-entrantly from inside this itemChanged handler (which runs in
        the middle of a delegate's two-role setModelData write) would
        clobber the pending second write and lose the cell's id.
        """
        if self._filling:
            return
        if (
            not self._append_pending
            and self.alloc_table.rowCount() >= 2
            and item.row() == self.alloc_table.rowCount() - 2  # last data row
            and self._row_filled(item.row())
        ):
            self._append_pending = True
            QTimer.singleShot(0, self._append_row_if_last_filled)
        self.update_totals()

    def _append_row_if_last_filled(self) -> None:
        """Insert an empty data row before the totals row when it is filled (deferred)."""
        self._append_pending = False
        if self._filling:
            return
        rows = self.alloc_table.rowCount()
        if rows >= 2 and self._row_filled(rows - 2):
            self._insert_empty_row_before_totals()
            self.update_totals()

    def allocations(self) -> list[tuple[int | None, int | None, str]]:
        """The filled allocation rows as ``(phase_id, subproject_id, quantity text)``.

        The last table row (the grand-total row) is not a data row.
        """
        rows = []
        for row in range(max(0, self.alloc_table.rowCount() - 1)):
            if not self._row_filled(row):
                continue
            phase_item = self.alloc_table.item(row, self.PHASE_COL)
            sub_item = self.alloc_table.item(row, self.SUBPROJECT_COL)
            qty_item = self.alloc_table.item(row, self.QUANTITY_COL)
            rows.append(
                (
                    phase_item.data(Qt.ItemDataRole.UserRole) if phase_item else None,
                    sub_item.data(Qt.ItemDataRole.UserRole) if sub_item else None,
                    qty_item.text() if qty_item else "",
                )
            )
        return rows

    def update_totals(self) -> None:
        """Recompute the read-only row totals and the grand totals.

        Per row, the local-total column is quantity x unit price formatted
        in the selected currency and "Total" converts it into the project's
        primary currency via the project's exchange-rate table (buy price for
        costs, sell price for credits). When the unit of measure is
        deactivated, the quantity column holds the cost directly and the
        row total is that amount (no multiplication). Rows without a valid
        quantity show empty totals. Empty or invalid price input clears all
        totals in unit mode.
        """
        self._apply_alloc_headers()
        self._filling = True
        try:
            if self.project is None:
                return
            use_unit = self.use_unit_checkbox.isChecked()
            if use_unit:
                try:
                    price = parse_number(self.price_input.text(), "unit price")
                except ValidationError:
                    price = None
            else:
                price = 0.0  # the price field is locked; the amount is entered directly
            currency_code = selected_currency_code(self.currency_combo) or (
                self.project.currency_code
            )
            local_currency = (
                self.storage.get_currency(currency_code) if currency_code else None
            )
            default_currency = (
                self.storage.get_currency(self.project.currency_code)
                if self.project.currency_code
                else None
            )
            grand_local = 0.0
            grand_default = 0.0
            for row in range(max(0, self.alloc_table.rowCount() - 1)):
                qty_item = self.alloc_table.item(row, self.QUANTITY_COL)
                qty_text = qty_item.text().strip() if qty_item else ""
                try:
                    quantity = parse_number(qty_text, "quantity") if qty_text else None
                except ValidationError:
                    quantity = None
                local_cell = self.alloc_table.item(row, self.TOTAL_LOCAL_COL)
                default_cell = self.alloc_table.item(row, self.TOTAL_DEFAULT_COL)
                if quantity is None or (use_unit and price is None):
                    if local_cell:
                        local_cell.setText("")
                    if default_cell:
                        default_cell.setText("")
                    continue
                amount = quantity * price if use_unit else quantity
                default_amount = self.storage.convert_amount(
                    self.project.id, currency_code, amount
                )
                if local_cell:
                    local_cell.setText(format_amount(amount, local_currency))
                if default_cell:
                    default_cell.setText(format_amount(default_amount, default_currency))
                grand_local += amount
                grand_default += default_amount
            # the grand totals live in the last table row
            totals_row = self.alloc_table.rowCount() - 1
            local_total_cell = self.alloc_table.item(totals_row, self.TOTAL_LOCAL_COL)
            default_total_cell = self.alloc_table.item(totals_row, self.TOTAL_DEFAULT_COL)
            if local_total_cell is not None:
                local_total_cell.setText(format_amount(grand_local, local_currency))
            if default_total_cell is not None:
                default_total_cell.setText(
                    format_amount(grand_default, default_currency)
                )
            # in direct-cost mode the cost column's last cell shows the grand
            # total of the entered costs, with the item's currency
            qty_total_cell = self.alloc_table.item(totals_row, self.QUANTITY_COL)
            if qty_total_cell is not None:
                qty_total_cell.setText(
                    format_amount(grand_local, local_currency) if not use_unit else ""
                )
        finally:
            self._filling = False
        self._adjust_table_height()

    def grand_total_cells(self) -> tuple:
        """The grand-total cells of the last table row (local, project currency)."""
        row = self.alloc_table.rowCount() - 1
        return (
            self.alloc_table.item(row, self.TOTAL_LOCAL_COL),
            self.alloc_table.item(row, self.TOTAL_DEFAULT_COL),
        )

    def _adjust_table_height(self) -> None:
        """Fit the table's fixed height to its current row count."""
        rows = self.alloc_table.rowCount()
        header_height = self.alloc_table.horizontalHeader().height()
        vheader = self.alloc_table.verticalHeader()
        rows_height = sum(vheader.sectionSize(r) for r in range(rows))
        if rows and rows_height == 0:
            rows_height = rows * vheader.defaultSectionSize()
        height = header_height + rows_height + 2 * self.alloc_table.frameWidth() + 2
        self.alloc_table.setFixedHeight(max(height, header_height + 4))

    def showEvent(self, event) -> None:
        """Re-fit the table height once the widget has its real metrics."""
        super().showEvent(event)
        self._adjust_table_height()

    def show_new(self, project: Project) -> None:
        """Switch to create mode: empty fields (incl. an empty CBS code), one empty row.

        New items use the unit of measure (checkbox checked, unit and price
        fields enabled).
        """
        self.project = project
        self.creating = True
        self.item_id = None
        self.description_input.clear()
        self.price_input.clear()
        self.notes_edit.clear()
        self.use_unit_checkbox.setChecked(True)
        self._load_codes(project)  # resets the picker: empty field in create mode
        fill_unit_combo(self.unit_combo, self.storage)
        self._select_unit(None)  # new items start without a unit of measure
        fill_currency_combo(self.currency_combo, self.storage)
        code = project.currency_code or self.storage.default_currency_code()
        index = self.currency_combo.findData(code)
        if index >= 0:
            self.currency_combo.setCurrentIndex(index)
        self._set_alloc_choices(project)
        self._filling = True
        try:
            self.alloc_table.setRowCount(0)
            self._append_data_row()  # the empty row new entries are made in
            self._add_totals_row()
        finally:
            self._filling = False
            self._append_pending = False
        self.delete_button.setVisible(False)
        self.set_error("")
        self.update_totals()

    def show_item(self, project: Project, item: LineItem) -> None:
        """Switch to edit mode and fill the fields with the item's data.

        The allocation rows come from storage; a legacy item without stored
        allocations gets a single unassigned row carrying its whole quantity.
        One empty row is always appended at the end, so further cost rows
        can be added (filling the last row appends the next empty one).

        A legacy item whose code is not a lowest-level entry keeps that
        code as an extra picker entry, so it stays selected and saving
        without reassignment fails validation with the leaf-rule error.
        """
        self.project = project
        self.creating = False
        self.item_id = item.id
        self.use_unit_checkbox.setChecked(bool(item.use_unit))
        self.description_input.setText(item.description)
        self.notes_edit.setPlainText(item.notes or "")
        self.price_input.setText(format_amount(item.unit_price))
        self._load_codes(project)
        self._select_code(item.cbs_code)
        fill_unit_combo(self.unit_combo, self.storage)
        self._select_unit(item.unit_code)
        fill_currency_combo(self.currency_combo, self.storage)
        code = item.currency_code or project.currency_code
        index = self.currency_combo.findData(code)
        if index >= 0:
            self.currency_combo.setCurrentIndex(index)
        self._set_alloc_choices(project)
        allocations = self.storage.allocations_for_item(item.id)
        self._filling = True
        try:
            self.alloc_table.setRowCount(0)
            if allocations:
                for alloc in allocations:
                    self._append_data_row(alloc.phase_id, alloc.subproject_id, f"{alloc.quantity:g}")
            else:
                self._append_data_row(None, None, f"{item.quantity:g}")
            self._append_data_row()  # empty row for adding further costs
            self._add_totals_row()
        finally:
            self._filling = False
            self._append_pending = False
        self.delete_button.setVisible(True)
        self.set_error("")
        self.update_totals()

    def field_values(self) -> dict[str, object]:
        """The raw field texts plus the selected CBS code and unit code.

        The numeric texts (unit price, allocation quantities) are parsed by the
        owning screen (controller coordination), not here; the item's quantity
        is the sum of the allocation quantities.
        """
        return {
            "description": self.description_input.text(),
            "notes": self.notes_edit.toPlainText(),
            "unit_price": self.price_input.text(),
            "cbs_code": self.selected_code(),
            "use_unit": self.use_unit_checkbox.isChecked(),
            "unit_code": selected_unit_code(self.unit_combo),
            "currency_code": selected_currency_code(self.currency_combo),
        }
