"""Boîte de dialogue « Exporter le manuscrit » : format, délimiteur entre nodes, police/alignement uniformes.
Les réglages sont persistés globalement (QSettings) et restaurés à la réouverture du dialogue."""

import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTextBrowser,
    QVBoxLayout,
)

from ..core import prefs
from ..core.fonts import DEFAULT_FONT, MANUSCRIPT_FONTS
from ..core.i18n import tr

DELIMITER_TYPES = ("title", "space", "custom", "none")
FORMAT_KINDS = ("odt", "pdf", "docx")
ALIGNMENTS = (
    ("left", Qt.AlignmentFlag.AlignLeft),
    ("center", Qt.AlignmentFlag.AlignHCenter),
    ("right", Qt.AlignmentFlag.AlignRight),
    ("justify", Qt.AlignmentFlag.AlignJustify),
)


class PreviewDialog(QDialog):
    """Aperçu du manuscrit tel qu'il sera exporté (QTextBrowser sur le QTextDocument assemblé)."""

    def __init__(self, document, parent=None):
        """Affiche le document d'aperçu en lecture seule."""
        super().__init__(parent)
        self.setWindowTitle(tr("export_preview"))
        self.resize(700, 600)
        layout = QVBoxLayout(self)
        view = QTextBrowser(self)
        view.setHtml(document.toHtml())
        layout.addWidget(view)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class ExportDialog(QDialog):
    """Dialogue d'export du manuscrit : format, délimiteur entre les nodes et options de police/alignement uniformes."""

    def __init__(self, parent=None, preview_handler=None):
        """Construit le dialogue : ODT sélectionné par défaut, délimiteur « titre du node », panneau uniforme replié.
        `preview_handler` : callable sans argument retournant le QTextDocument d'aperçu (bouton « Aperçu… »)."""
        super().__init__(parent)
        self._preview_handler = preview_handler
        self.setWindowTitle(tr("export_dialog_title"))
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.format_box = QComboBox()
        for kind in FORMAT_KINDS:
            self.format_box.addItem(kind.upper(), kind)
        self.format_box.setCurrentIndex(0)
        form.addRow(tr("export_format"), self.format_box)

        self.delimiter_box = QComboBox()
        for kind in DELIMITER_TYPES:
            self.delimiter_box.addItem(tr("delimiter_" + kind), kind)
        self.delimiter_box.currentIndexChanged.connect(self._sync_delimiter_widgets)
        form.addRow(tr("export_delimiter"), self.delimiter_box)

        self.space_spin = QSpinBox()
        self.space_spin.setRange(1, 20)
        self.space_spin.setValue(3)
        self._space_label = QLabel(tr("delimiter_space_count"))
        form.addRow(self._space_label, self.space_spin)

        self.custom_edit = QLineEdit()
        self._custom_label = QLabel(tr("delimiter_custom_text"))
        form.addRow(self._custom_label, self.custom_edit)
        spaces_row = QHBoxLayout()
        self.space_before_check = QCheckBox(tr("delimiter_space_before"))
        self.space_before_check.setChecked(True)
        self.space_after_check = QCheckBox(tr("delimiter_space_after"))
        self.space_after_check.setChecked(True)
        spaces_row.addWidget(self.space_before_check)
        spaces_row.addWidget(self.space_after_check)
        spaces_row.addStretch(1)
        self._spaces_label = QLabel(tr("delimiter_spaces"))
        form.addRow(self._spaces_label, spaces_row)
        layout.addLayout(form)

        self.uniform_check = QCheckBox(tr("export_uniform"))
        layout.addWidget(self.uniform_check)
        self.uniform_panel = QGroupBox()
        self.uniform_panel.setEnabled(False)
        self.uniform_check.toggled.connect(self.uniform_panel.setEnabled)
        uniform_form = QFormLayout(self.uniform_panel)
        self.font_box = QComboBox()
        self.font_box.addItems(MANUSCRIPT_FONTS)
        self.font_box.setCurrentText(DEFAULT_FONT)
        uniform_form.addRow(tr("uniform_font"), self.font_box)
        self.size_spin = QSpinBox()
        self.size_spin.setRange(6, 72)
        self.size_spin.setValue(12)
        uniform_form.addRow(tr("uniform_size"), self.size_spin)
        self.align_box = QComboBox()
        for key, _flag in ALIGNMENTS:
            self.align_box.addItem(tr("align_" + key), key)
        uniform_form.addRow(tr("uniform_align"), self.align_box)
        layout.addWidget(self.uniform_panel)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        buttons_row = QHBoxLayout()
        self.preview_btn = QPushButton(tr("export_preview"))
        self.preview_btn.clicked.connect(self._show_preview)
        self.preview_btn.setEnabled(preview_handler is not None)
        buttons_row.addWidget(self.preview_btn)
        buttons_row.addStretch(1)
        buttons_row.addWidget(self.buttons)
        layout.addLayout(buttons_row)
        self._load_settings()  # restaure les derniers réglages d'export persistés
        for sig in (
            self.format_box.currentIndexChanged, self.delimiter_box.currentIndexChanged,
            self.space_spin.valueChanged, self.custom_edit.textChanged,
            self.space_before_check.toggled, self.space_after_check.toggled,
            self.uniform_check.toggled, self.font_box.currentTextChanged,
            self.size_spin.valueChanged, self.align_box.currentIndexChanged,
        ):
            sig.connect(self._save_settings)  # sauvegardé dès modification
        self._sync_delimiter_widgets()

    def _load_settings(self) -> None:
        """Restaure format, délimiteur et options uniformes persistés (QSettings), avec valeurs par défaut sûres."""
        fmt = prefs.get_value("export_format", "odt")
        idx = self.format_box.findData(fmt)
        self.format_box.setCurrentIndex(idx if idx >= 0 else 0)
        try:
            delimiter = json.loads(prefs.get_value("export_delimiter", "null") or "null") or {}
        except (TypeError, ValueError):
            delimiter = {}
        kind = delimiter.get("type", "title")
        idx = self.delimiter_box.findData(kind)
        self.delimiter_box.setCurrentIndex(idx if idx >= 0 else 0)
        if kind == "space":
            self.space_spin.setValue(max(1, min(20, int(delimiter.get("count", 3)))))
        if kind == "custom":
            self.custom_edit.setText(str(delimiter.get("text", "")))
            self.space_before_check.setChecked(bool(delimiter.get("space_before", True)))
            self.space_after_check.setChecked(bool(delimiter.get("space_after", True)))
        try:
            uniform = json.loads(prefs.get_value("export_uniform", "null") or "null")
        except (TypeError, ValueError):
            uniform = None
        if isinstance(uniform, dict):
            self.uniform_check.setChecked(True)
            self.font_box.setCurrentText(str(uniform.get("family") or DEFAULT_FONT))
            self.size_spin.setValue(max(6, min(72, int(float(uniform.get("point_size") or 12)))))
            for key, flag in ALIGNMENTS:
                if flag == uniform.get("alignment"):
                    idx = self.align_box.findData(key)
                    if idx >= 0:
                        self.align_box.setCurrentIndex(idx)
                    break
        else:
            self.uniform_check.setChecked(False)

    def _save_settings(self) -> None:
        """Persiste les réglages actuels du dialogue (format, délimiteur, uniforme) dans les préférences globales."""
        prefs.set_value("export_format", self.format_box.currentData())
        prefs.set_value("export_delimiter", json.dumps(self.delimiter()))
        prefs.set_value("export_uniform", json.dumps(self.uniform_options()))

    def _show_preview(self) -> None:
        """Ouvre l'aperçu du manuscrit avec les réglages actuels du dialogue (délimiteur, uniforme)."""
        if self._preview_handler is None:
            return
        PreviewDialog(self._preview_handler(), self).exec()

    def _sync_delimiter_widgets(self) -> None:
        """Affiche UNIQUEMENT les champs propres au délimiteur choisi (les autres sont masqués, pas grisés)."""
        kind = self.delimiter_box.currentData()
        self._space_label.setVisible(kind == "space")
        self.space_spin.setVisible(kind == "space")
        custom = kind == "custom"
        self._custom_label.setVisible(custom)
        self.custom_edit.setVisible(custom)
        self._spaces_label.setVisible(custom)
        self.space_before_check.setVisible(custom)
        self.space_after_check.setVisible(custom)

    def selected_format(self) -> str:
        """Retourne le format choisi (« odt », « pdf » ou « docx »)."""
        return self.format_box.currentData()

    def delimiter(self) -> dict:
        """Retourne le réglage du délimiteur entre nodes (type + count pour « space », text/espaces pour « custom »)."""
        kind = self.delimiter_box.currentData()
        if kind == "space":
            return {"type": "space", "count": self.space_spin.value()}
        if kind == "custom":
            return {
                "type": "custom",
                "text": self.custom_edit.text(),
                "space_before": self.space_before_check.isChecked(),
                "space_after": self.space_after_check.isChecked(),
            }
        return {"type": kind}

    def uniform_options(self) -> dict | None:
        """Retourne les options de police/alignement uniformes si la case est cochée, sinon None."""
        if not self.uniform_check.isChecked():
            return None
        flag = dict(ALIGNMENTS)[self.align_box.currentData()]
        return {
            "family": self.font_box.currentText(),
            "point_size": float(self.size_spin.value()),
            "alignment": flag,
        }
