"""Dialogue « Chat IA » dédié : clé API Mistral + modèle, enregistrés HORS du cocon (jamais dans project.json)."""

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QGroupBox, QLabel, QLineEdit, QVBoxLayout

from ..core import aichat
from ..core.i18n import tr
from ..core.project import Project


class AIConfigDialog(QDialog):
    """Dialogue de configuration du chat IA : clé API (champ masqué) et modèle Mistral."""

    def __init__(self, project: Project, parent=None):
        """Pré-remplit la clé et le modèle actuels du projet (lus hors du cocon)."""
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(tr("menu_chat_config"))
        layout = QVBoxLayout(self)
        box = QGroupBox(tr("ai_section"))
        form = QFormLayout(box)
        creds = aichat.load_credentials(project.root)
        self.key_edit = QLineEdit(creds["api_key"])
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow(tr("ai_api_key"), self.key_edit)
        hint = QLabel(tr("ai_api_key_hint"))
        hint.setWordWrap(True)
        form.addRow(hint)
        self.model_box = QComboBox()
        self.model_box.setEditable(True)
        self.model_box.addItem(creds["model"] or aichat.DEFAULT_MODEL)
        self.model_box.setCurrentText(creds["model"] or aichat.DEFAULT_MODEL)
        form.addRow(tr("ai_model"), self.model_box)
        layout.addWidget(box)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    def accept(self) -> None:
        """Enregistre la clé et le modèle hors du cocon, puis valide le dialogue."""
        aichat.save_credentials(self.project.root, self.key_edit.text(), self.model_box.currentText())
        super().accept()
