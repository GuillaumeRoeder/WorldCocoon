"""Dialogue « Fiche personnage » : champs nom, âge, description et sticker (choix parmi les stickers du projet)."""

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)

from ..core.i18n import tr


class CharacterDialog(QDialog):
    """Fiche personnage éditable : nom (ligne), âge (ligne), description (multi-lignes), sticker (combo)."""

    def __init__(self, character: dict, stickers: list | None = None, parent=None):
        """Construit le dialogue pré-rempli avec la fiche personnage (dict id/name/age/description/sticker) et la liste des stickers du projet."""
        super().__init__(parent)
        self.setWindowTitle(tr("character_sheet"))
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name_edit = QLineEdit(character.get("name", ""))
        self.age_edit = QLineEdit(character.get("age", ""))
        self.desc_edit = QPlainTextEdit(character.get("description", ""))
        self.desc_edit.setMinimumHeight(120)
        self.sticker_combo = QComboBox()
        self.sticker_combo.addItem(tr("no_sticker"), None)
        current = character.get("sticker")
        for index, sticker in enumerate(stickers or []):
            self.sticker_combo.addItem(sticker.get("label") or sticker.get("color", ""), sticker["id"])
            if sticker["id"] == current:
                self.sticker_combo.setCurrentIndex(index + 1)
        form.addRow(tr("char_name"), self.name_edit)
        form.addRow(tr("char_age"), self.age_edit)
        form.addRow(tr("char_description"), self.desc_edit)
        form.addRow(tr("char_sticker"), self.sticker_combo)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def apply(self) -> dict:
        """Retourne les champs saisis (name/age/description/sticker) sans fermer le dialogue."""
        return {
            "name": self.name_edit.text().strip(),
            "age": self.age_edit.text().strip(),
            "description": self.desc_edit.toPlainText(),
            "sticker": self.sticker_combo.currentData(),
        }
