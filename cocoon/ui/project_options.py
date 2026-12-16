"""Boîte de dialogue « Options du projet » : renommer le projet + régler la tabulation par défaut (retrait manuscrit, en cm)."""

from PySide6.QtWidgets import QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QVBoxLayout

from ..core import cloud, prefs
from ..core.fonts import MANUSCRIPT_FONTS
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
        self.enter_check = QCheckBox(tr("enter_indent_label"))
        self.enter_check.setChecked(project.get_enter_indent())
        form.addRow(self.enter_check)
        self.font_box = QComboBox()
        self.font_box.addItems(MANUSCRIPT_FONTS)
        current_font = project.get_default_font()
        if current_font not in MANUSCRIPT_FONTS:
            self.font_box.insertItem(0, current_font)
        self.font_box.setCurrentText(current_font)
        form.addRow(tr("font_label"), self.font_box)
        self.ac_spin = QSpinBox()
        self.ac_spin.setRange(1, 5)
        self.ac_spin.setValue(prefs.ac_min_chars())
        form.addRow(tr("ac_min_chars_label"), self.ac_spin)
        layout.addLayout(form)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(line)
        section = QLabel(tr("cloud_section"))
        section.setStyleSheet("font-weight: bold;")
        layout.addWidget(section)
        cloud_form = QFormLayout()
        cfg = cloud.get_cloud_config(project.data) or {}
        path_row = QHBoxLayout()
        self.cloud_path_edit = QLineEdit(cfg.get("path", ""))
        btn_browse = QPushButton(tr("cloud_browse"))
        btn_browse.clicked.connect(self._browse_cloud_path)
        path_row.addWidget(self.cloud_path_edit)
        path_row.addWidget(btn_browse)
        cloud_form.addRow(tr("cloud_path_label"), path_row)
        self.cloud_password_edit = QLineEdit(cfg.get("password", ""))
        self.cloud_password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        cloud_form.addRow(tr("cloud_password_label"), self.cloud_password_edit)
        hint = QLabel(tr("cloud_password_hint"))
        hint.setWordWrap(True)
        cloud_form.addRow(hint)
        layout.addLayout(cloud_form)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.setWindowTitle(tr("project_options"))

    def _browse_cloud_path(self) -> None:
        """Ouvre un sélecteur de dossier pour le dossier cloud synchronisé."""
        folder = QFileDialog.getExistingDirectory(self, tr("cloud_path_label"), options=QFileDialog.Option.DontUseNativeDialog)
        if folder:
            self.cloud_path_edit.setText(folder)

    def apply(self) -> str | None:
        """Applique les options (renomme le projet si le nom n'est pas vide + tabulation + retrait à l'Entrée + config cloud) ; retourne le nouveau nom ou None."""
        name = self.project.rename_project(self.name_edit.text())
        self.project.set_tab_stop_cm(self.tab_spin.value())
        self.project.set_enter_indent(self.enter_check.isChecked())
        self.project.set_default_font(self.font_box.currentText())
        prefs.set_ac_min_chars(self.ac_spin.value())
        path = self.cloud_path_edit.text().strip()
        if path:
            cloud.set_cloud_config(self.project.data, path, self.cloud_password_edit.text())
            self.project.save()
        elif cloud.get_cloud_config(self.project.data) is not None:
            self.project.data.pop(cloud.CLOUD_KEY, None)
            self.project.save()
        return name

    def accept(self) -> None:
        """Valide le dialogue (les options sont appliquées même si le nom est vide : l'ancien nom est conservé)."""
        self.apply()
        super().accept()
