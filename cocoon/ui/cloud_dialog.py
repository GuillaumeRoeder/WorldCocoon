"""Panneau de configuration cloud d'un projet : choix du fournisseur, dossier cloud et code
d'accès optionnel (chiffrement côté client). La config est persistée dans `project.json` (`cloud`)
avec l'id unique du projet (`cloud_id`)."""

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from ..core import cloud as cloud_core
from ..core.i18n import tr
from ..core.project import Project


class CloudDialog(QDialog):
    """Dialogue de configuration cloud : fournisseur + dossier + code optionnel."""

    def __init__(self, project: Project, parent=None):
        """Pré-remplit depuis la config cloud existante du projet (si présente)."""
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(tr("cloud_dialog_title"))
        layout = QVBoxLayout(self)
        cfg = cloud_core.get_cloud_config(project.data) or {}
        row_p = QHBoxLayout()
        row_p.addWidget(QLabel(tr("cloud_provider")))
        self.provider_combo = QComboBox()
        for provider in cloud_core.PROVIDERS:
            self.provider_combo.addItem(tr("cloud_provider_" + provider), provider)
        idx = self.provider_combo.findData(cfg.get("provider", cloud_core.PROVIDER_LOCAL))
        self.provider_combo.setCurrentIndex(idx if idx >= 0 else 0)
        row_p.addWidget(self.provider_combo, 1)
        layout.addLayout(row_p)
        row_path = QHBoxLayout()
        row_path.addWidget(QLabel(tr("cloud_path")))
        self.path_edit = QLineEdit(cfg.get("path", ""))
        btn_browse = QPushButton(tr("cloud_browse"))
        btn_browse.clicked.connect(self._browse)
        row_path.addWidget(self.path_edit, 1)
        row_path.addWidget(btn_browse)
        layout.addLayout(row_path)
        layout.addWidget(QLabel(tr("cloud_code")))
        self.code_edit = QLineEdit(cfg.get("code", ""))
        self.code_edit.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.code_edit)
        hint = QLabel(tr("cloud_code_hint"))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addWidget(QLabel(tr("cloud_id_label").format(cid=cloud_core.get_cloud_id(project.data))))
        btn_save = QPushButton(tr("cloud_save"))
        btn_save.clicked.connect(self._save)
        layout.addWidget(btn_save)

    def _browse(self) -> None:
        """Sélecteur de dossier pour le dossier cloud."""
        path = QFileDialog.getExistingDirectory(self, tr("cloud_path"), self.path_edit.text() or "", options=QFileDialog.Option.DontUseNativeDialog)
        if path:
            self.path_edit.setText(path)

    def _save(self) -> None:
        """Persiste la config cloud dans le projet (avec id unique) puis ferme."""
        path = self.path_edit.text().strip()
        if not path:
            self.path_edit.setFocus()
            return
        cloud_core.set_cloud_config(
            self.project.data,
            self.provider_combo.currentData(),
            path,
            self.code_edit.text(),
        )
        self.project.force_save()
        self.accept()
