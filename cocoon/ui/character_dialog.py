"""Dialogue « Fiche personnage » : champs nom, âge et description d'un personnage du projet."""

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)

from ..core.i18n import tr


class CharacterDialog(QDialog):
    """Fiche personnage éditable : nom (ligne), âge (ligne), description (texte multi-lignes)."""

    def __init__(self, character: dict, parent=None):
        """Construit le dialogue pré-rempli avec la fiche personnage donnée (dict id/name/age/description)."""
        super().__init__(parent)
        self.setWindowTitle(tr("character_sheet"))
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name_edit = QLineEdit(character.get("name", ""))
        self.age_edit = QLineEdit(character.get("age", ""))
        self.desc_edit = QPlainTextEdit(character.get("description", ""))
        self.desc_edit.setMinimumHeight(120)
        form.addRow(tr("char_name"), self.name_edit)
        form.addRow(tr("char_age"), self.age_edit)
        form.addRow(tr("char_description"), self.desc_edit)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def apply(self) -> dict:
        """Retourne les champs saisis (name/age/description) sans fermer le dialogue."""
        return {
            "name": self.name_edit.text().strip(),
            "age": self.age_edit.text().strip(),
            "description": self.desc_edit.toPlainText(),
        }
