
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QPlainTextEdit,
    QVBoxLayout,
)

from ..core.i18n import tr
from ..core.project import COMMENT_COLORS


class CommentDialog(QDialog):
    """Popup d'ajout d'un commentaire éditeur : grande zone de texte + couleur choisie dans une liste prédéfinie (pastille colorée)."""

    def __init__(self, parent=None):
        """Construit la popup : zone de texte multi-lignes (hauteur 140) et combo de couleurs prédéfinies."""
        super().__init__(parent)
        self.setWindowTitle(tr("editor_add_comment"))
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.text_edit = QPlainTextEdit()
        self.text_edit.setMinimumHeight(140)
        self.text_edit.setPlaceholderText(tr("editor_comment_text"))
        self.color_combo = QComboBox()
        for name, hex_color in COMMENT_COLORS.items():
            pix = QPixmap(16, 16)
            pix.fill(QColor(hex_color))
            self.color_combo.addItem(QIcon(pix), tr("comment_color_" + name), name)
        form.addRow(tr("editor_comment_text"), self.text_edit)
        form.addRow(tr("editor_comment_color"), self.color_combo)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> tuple:
        """Retourne (texte saisi, nom de la couleur choisie)."""
        return self.text_edit.toPlainText().strip(), str(self.color_combo.currentData())
