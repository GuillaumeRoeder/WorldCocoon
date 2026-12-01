"""Boîte de dialogue « Options du projet » (v1 : renommer le projet)."""

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QVBoxLayout

from ..core.i18n import tr
from ..core.project import Project


class ProjectOptionsDialog(QDialog):
    """Dialogue d'options du projet ouvert ; v1 ne contient que le renommage."""

    def __init__(self, project: Project, parent=None):
        """Construit le dialogue avec le nom actuel du projet pré-rempli."""
        super().__init__(parent)
        self.project = project
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name_edit = QLineEdit(project.data.get("name", ""))
        form.addRow(tr("project_name"), self.name_edit)
        layout.addLayout(form)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.setWindowTitle(tr("project_options"))

    def apply(self) -> str | None:
        """Applique les options (renomme le projet si le nom n'est pas vide) ; retourne le nouveau nom ou None."""
        return self.project.rename_project(self.name_edit.text())

    def accept(self) -> None:
        """Valide le dialogue uniquement si apply() réussit (nom non vide)."""
        if self.apply() is not None:
            super().accept()
