
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr
from ..core.project import CHARACTER_FIELD_SIZES, new_id

FIELD_HEIGHTS = {"small": 40, "medium": 100, "large": 200}  # hauteur fixe de la zone de texte selon la taille choisie


class CharacterDialog(QDialog):
    """Fiche personnage éditable : nom (ligne), âge (ligne), description (multi-lignes), sticker (combo),
    puis champs libres personnalisés (titre + taille petit/moyen/grand + texte, supprimables un par un, bouton + en bas)."""

    def __init__(self, character: dict, stickers: list | None = None, parent=None):
        """Construit le dialogue pré-rempli avec la fiche personnage (dict id/name/age/description/sticker/fields) et la liste des stickers du projet."""
        super().__init__(parent)
        self.setWindowTitle(tr("character_sheet"))
        self._field_rows: list = []  # [{fid, title_edit, size_combo, text_edit, row_widget}]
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

        self.fields_container = QWidget()
        self.fields_layout = QVBoxLayout(self.fields_container)
        self.fields_layout.setContentsMargins(0, 0, 0, 0)
        for field in character.get("fields", []):
            self._add_field_row(field)
        layout.addWidget(self.fields_container)
        self.btn_add_field = QPushButton(tr("char_field_add"))
        self.btn_add_field.clicked.connect(lambda checked=False: self._add_field_row())
        layout.addWidget(self.btn_add_field)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _add_field_row(self, field: dict | None = None) -> None:
        """Ajoute une ligne de champ libre (titre + taille + texte + bouton supprimer) pré-remplie si field donné."""
        field = field or {}
        row = QWidget()
        row_layout = QVBoxLayout(row)
        row_layout.setContentsMargins(0, 4, 0, 4)
        header = QHBoxLayout()
        title_edit = QLineEdit(str(field.get("title") or ""))
        title_edit.setPlaceholderText(tr("char_field_title"))
        header.addWidget(title_edit)
        size_combo = QComboBox()
        for size in CHARACTER_FIELD_SIZES:
            size_combo.addItem(tr("char_field_size_" + size), size)
        size_combo.setCurrentIndex(size_combo.findData(field.get("size") or "medium"))
        header.addWidget(size_combo)
        del_btn = QToolButton()
        del_btn.setText("✕")
        del_btn.setToolTip(tr("char_field_delete"))
        header.addWidget(del_btn)
        row_layout.addLayout(header)
        text_edit = QPlainTextEdit(str(field.get("text") or ""))
        self._apply_field_height(text_edit, str(size_combo.currentData()))
        size_combo.currentIndexChanged.connect(
            lambda _index, edit=text_edit, combo=size_combo: self._apply_field_height(edit, str(combo.currentData()))
        )
        row_layout.addWidget(text_edit)
        del_btn.clicked.connect(lambda checked=False, r=row: self._remove_field_row(r))
        self.fields_layout.addWidget(row)
        self._field_rows.append({
            "fid": str(field.get("id") or "") or new_id(),
            "row": row,
            "title_edit": title_edit,
            "size_combo": size_combo,
            "text_edit": text_edit,
        })

    def _remove_field_row(self, row: QWidget) -> None:
        """Supprime une ligne de champ libre (widget + entrée dans la liste)."""
        self._field_rows = [r for r in self._field_rows if r["row"] is not row]
        self.fields_layout.removeWidget(row)
        row.deleteLater()

    @staticmethod
    def _apply_field_height(text_edit: QPlainTextEdit, size: str) -> None:
        """Applique la hauteur fixe de la zone de texte selon la taille (petit/moyen/grand)."""
        height = FIELD_HEIGHTS.get(size, FIELD_HEIGHTS["medium"])
        text_edit.setMinimumHeight(height)
        text_edit.setMaximumHeight(height)

    def apply(self) -> dict:
        """Retourne les champs saisis (name/age/description/sticker + fields libres) sans fermer le dialogue."""
        return {
            "name": self.name_edit.text().strip(),
            "age": self.age_edit.text().strip(),
            "description": self.desc_edit.toPlainText(),
            "sticker": self.sticker_combo.currentData(),
            "fields": [
                {
                    "id": r["fid"],
                    "title": r["title_edit"].text().strip(),
                    "size": str(r["size_combo"].currentData()),
                    "text": r["text_edit"].toPlainText(),
                }
                for r in self._field_rows
            ],
        }
