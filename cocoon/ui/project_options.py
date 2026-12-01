"""Boîte de dialogue « Options du projet » : renommer le projet + régler la tabulation par défaut (retrait manuscrit, en cm)."""

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QLineEdit, QVBoxLayout

from ..core.i18n import tr
from ..core.project import Project


class ProjectOptionsDialog(QDialog):
    """Dialogue d'options du projet ouvert : nom et tabulation par défaut (persistés dans project.json)."""

    def __init__(self, project: Project, parent=None):
        """Construit le dialogue avec le nom actuel et la tabulation actuelle du projet pré-remplis."""
        super().__init__(parent)
        self.project = project
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name_edit = QLineEdit(project.data.get("name", ""))
        form.addRow(tr("project_name"), self.name_edit)
        self.tab_spin = QDoubleSpinBox()
        self.tab_spin.setRange(0.0, 5.0)
        self.tab_spin.setSingleStep(0.25)
        self.tab_spin.setSuffix(" cm")
        self.tab_spin.setValue(project.get_tab_stop_cm())
        form.addRow(tr("tab_stop_label"), self.tab_spin)
        layout.addLayout(form)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.setWindowTitle(tr("project_options"))

    def apply(self) -> str | None:
        """Applique les options (renomme le projet si le nom n'est pas vide + tabulation) ; retourne le nouveau nom ou None."""
        name = self.project.rename_project(self.name_edit.text())
        self.project.set_tab_stop_cm(self.tab_spin.value())
        return name

    def accept(self) -> None:
        """Valide le dialogue (les options sont appliquées même si le nom est vide : l'ancien nom est conservé)."""
        self.apply()
        super().accept()
