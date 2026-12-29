"""Controller coordination for portable project and CBS-template containers."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from pinke.i18n import tr, trf
from pinke.portability import PortabilityError, read_container, write_container
from pinke.validation import ValidationError


class PortabilityController:
    """Coordinate selection, native dialogs, portability calls, and feedback."""

    def __init__(self, window: object) -> None:
        """Bind the controller to the main window and its storage facade."""
        self.window = window
        self.storage = window.storage

    @staticmethod
    def _pinke_path(path: str) -> str:
        """Apply the default suffix once and preserve an existing `.pinke`."""
        if not path:
            return ""
        return path if path.lower().endswith(".pinke") else f"{path}.pinke"

    def _save_path(self, title: str, suggested_name: str) -> str:
        """Ask for a native save destination with the Pinke name filter."""
        path, _selected_filter = QFileDialog.getSaveFileName(
            self.window,
            title,
            suggested_name,
            tr("Pinke containers (*.pinke)"),
        )
        return self._pinke_path(path)

    def _open_path(self, title: str) -> str:
        """Ask for a native Pinke container to import."""
        path, _selected_filter = QFileDialog.getOpenFileName(
            self.window,
            title,
            "",
            tr("Pinke containers (*.pinke)"),
        )
        return path

    def _show_error(self, error: Exception) -> None:
        """Show a localized error for portability, validation, or file failures."""
        if isinstance(error, ValidationError):
            text = str(error)
        elif isinstance(error, OSError):
            text = trf("The file operation failed: {error}", error=str(error))
        elif isinstance(error, PortabilityError):
            text = self._portability_error_text(error)
        else:
            text = trf("The operation failed: {error}", error=str(error))
        QMessageBox.warning(self.window, tr("Export / import"), text)

    def _portability_error_text(self, error: PortabilityError) -> str:
        """Map stable codec and storage error keys to localized messages."""
        key = error.message_key
        if key == "invalid_container_magic":
            return tr("The file is not a Pinke container.")
        if key == "unsupported_container_version":
            return trf(
                "Unsupported Pinke container version: {version}",
                version=error.fields.get("version"),
            )
        if key in {
            "invalid_header_length",
            "invalid_payload_length",
            "truncated_payload",
            "trailing_bytes",
        }:
            return tr("The Pinke container header or payload length is invalid.")
        if key == "wrong_package_kind":
            return tr("The package does not contain the expected object kind.")
        if key == "template_unavailable":
            return tr(
                "The assigned CBS template is unavailable. Import it first or export it with the project."
            )
        if key == "template_name_conflict":
            return trf(
                "A different CBS template already uses the name '{name}'.",
                name=error.fields.get("name"),
            )
        if key == "supporting_definition_conflict":
            kind = error.fields.get("kind")
            localized_kind = tr("Currency") if kind == "currency" else tr("Unit")
            return trf(
                "The local {kind} definition '{code}' differs from the package.",
                kind=localized_kind,
                code=error.fields.get("code"),
            )
        if key == "builtin_conflict":
            return tr("The built-in SIA BKP template conflicts with the package.")
        if key == "folder_not_found":
            return tr("The selected target folder no longer exists.")
        if key == "import_constraint_failed":
            return tr("The import violated a database constraint and was rolled back.")
        if key in {"project_not_found", "template_not_found"}:
            return tr("The selected object no longer exists.")
        return tr("The Pinke container is invalid, unsupported, or conflicting.")

    def _export_succeeded(self, name: str, path: str) -> None:
        """Show localized success feedback after an atomic container write."""
        QMessageBox.information(
            self.window,
            tr("Export / import"),
            trf("'{name}' was exported to '{path}'.", name=name, path=path),
        )

    def export_project(self) -> bool:
        """Export the selected project after asking about its assigned template."""
        project_id = self.window.selected_project_id()
        project = self.storage.get_project(project_id) if project_id is not None else None
        if project is None:
            QMessageBox.warning(
                self.window, tr("Export / import"), tr("Select a project first.")
            )
            return False
        path = self._save_path(tr("Export project…"), f"{project.name}.pinke")
        if not path:
            return False
        answer = QMessageBox.question(
            self.window,
            tr("Export project…"),
            tr("Should the assigned CBS template be included in the export?"),
            QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
            QMessageBox.Yes,
        )
        if answer == QMessageBox.Cancel:
            return False
        try:
            package = self.storage.build_project_export(
                project.id, include_template=answer == QMessageBox.Yes
            )
            write_container(path, package)
        except (PortabilityError, ValidationError, OSError) as error:
            self._show_error(error)
            return False
        self._export_succeeded(project.name, path)
        return True

    def export_template(self) -> bool:
        """Export the selected CBS template with its complete hierarchy."""
        template_id = self.window.selected_template_id()
        template = (
            self.storage.get_template(template_id) if template_id is not None else None
        )
        if template is None:
            QMessageBox.warning(
                self.window, tr("Export / import"), tr("Select a CBS template first.")
            )
            return False
        path = self._save_path(tr("Export CBS template…"), f"{template.name}.pinke")
        if not path:
            return False
        try:
            package = self.storage.build_template_export(template.id)
            write_container(path, package)
        except (PortabilityError, ValidationError, OSError) as error:
            self._show_error(error)
            return False
        self._export_succeeded(template.name, path)
        return True

    def import_project(self) -> bool:
        """Choose and import a project container through the native dialog."""
        path = self._open_path(tr("Import project…"))
        return self.import_path(path, expected_kind="project") if path else False

    def import_template(self) -> bool:
        """Choose and import a CBS-template container through the native dialog."""
        path = self._open_path(tr("Import CBS template…"))
        return self.import_path(path, expected_kind="template") if path else False

    def import_path(self, path: str | Path, *, expected_kind: str | None = None) -> bool:
        """Validate, inspect, confirm, and atomically import one container path."""
        try:
            package = read_container(path, expected_kind=expected_kind)
            kind = package.manifest.kind
            target_folder_id = (
                self.window.target_folder_id() if kind == "project" else None
            )
            inspection = self.storage.inspect_portability_import(
                package,
                expected_kind=kind,
                target_folder_id=target_folder_id,
            )
            if inspection.requires_confirmation:
                answer = QMessageBox.question(
                    self.window,
                    tr("Confirm import"),
                    inspection.summary,
                    QMessageBox.Yes | QMessageBox.Cancel,
                    QMessageBox.Cancel,
                )
                if answer != QMessageBox.Yes:
                    return False
            applied = self.storage.apply_portability_import(
                package,
                expected_kind=kind,
                target_folder_id=target_folder_id,
            )
        except (PortabilityError, ValidationError, OSError) as error:
            self._show_error(error)
            return False
        self.window.refresh_views()
        QMessageBox.information(
            self.window,
            tr("Export / import"),
            trf("'{name}' was imported successfully.", name=applied.object_name),
        )
        return True
