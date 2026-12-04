
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr
from ..core.project import CHARACTER_FIELD_SIZES, new_id

FIELD_HEIGHTS = {"small": 40, "medium": 100, "large": 200}  # hauteur fixe de la zone de texte selon la taille choisie


class CharacterFieldDialog(QDialog):
    """Petite popup de création d'un champ libre : nom (ligne) + taille (combo Petit/Moyen/Grand)."""

    def __init__(self, parent=None):
        """Construit la popup avec un champ nom et un choix de taille."""
        super().__init__(parent)
        self.setWindowTitle(tr("char_field_add"))
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText(tr("char_field_title"))
        self.size_combo = QComboBox()
        for size in CHARACTER_FIELD_SIZES:
            self.size_combo.addItem(tr("char_field_size_" + size), size)
        form.addRow(tr("char_field_name"), self.name_edit)
        form.addRow(tr("char_field_size"), self.size_combo)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> tuple:
        """Retourne (nom saisi, taille choisie)."""
        return self.name_edit.text().strip(), str(self.size_combo.currentData())


class CharacterDialog(QDialog):
    """Fiche personnage éditable : nom (ligne), âge (ligne), description (multi-lignes), sticker (combo),
    puis champs libres personnalisés (popup nom+taille à la création, label + zone de texte à la taille choisie,
    ✕ avec confirmation pour supprimer chaque champ)."""

    def __init__(self, character: dict, stickers: list | None = None, parent=None):
        """Construit le dialogue pré-rempli avec la fiche personnage (dict id/name/age/description/sticker/fields) et la liste des stickers du projet."""
        super().__init__(parent)
        self.setWindowTitle(tr("character_sheet"))
        self._field_rows: list = []  # [{fid, title, size, text_edit, row_widget}]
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
        self.btn_add_field.clicked.connect(self._on_add_field)
        layout.addWidget(self.btn_add_field)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_add_field(self) -> None:
        """Ouvre la petite popup (nom + taille) ; à la validation, ajoute le champ avec son label et sa zone de texte."""
        dialog = CharacterFieldDialog(self)
        if dialog.exec() and dialog.name_edit.text().strip():
            name, size = dialog.values()
            self._add_field_row({"id": new_id(), "title": name, "size": size, "text": ""})

    def _add_field_row(self, field: dict) -> None:
        """Ajoute une ligne de champ libre : label du titre + zone de texte à la taille choisie + bouton ✕."""
        title = str(field.get("title") or "").strip() or tr("char_field_untitled")
        size = str(field.get("size") or "medium")
        if size not in FIELD_HEIGHTS:
            size = "medium"
        row = QWidget()
        row_layout = QVBoxLayout(row)
        row_layout.setContentsMargins(0, 4, 0, 4)
        header = QHBoxLayout()
        title_label = QLabel(title)
        title_label.setObjectName("char_field_label")
        header.addWidget(title_label)
        header.addStretch(1)
        del_btn = QToolButton()
        del_btn.setText("✕")
        del_btn.setToolTip(tr("char_field_delete"))
        header.addWidget(del_btn)
        row_layout.addLayout(header)
        text_edit = QPlainTextEdit(str(field.get("text") or ""))
        height = FIELD_HEIGHTS[size]
        text_edit.setMinimumHeight(height)
        text_edit.setMaximumHeight(height)
        row_layout.addWidget(text_edit)
        del_btn.clicked.connect(lambda checked=False, r=row: self._remove_field_row(r))
        self.fields_layout.addWidget(row)
        self._field_rows.append({
            "fid": str(field.get("id") or "") or new_id(),
            "title": title,
            "size": size,
            "text_edit": text_edit,
            "row": row,
        })

    def _remove_field_row(self, row: QWidget) -> None:
        """Supprime une ligne de champ libre après popup de confirmation (sécurité, Non par défaut)."""
        entry = next((r for r in self._field_rows if r["row"] is row), None)
        if entry is None:
            return
        answer = QMessageBox.question(
            self,
            tr("char_field_delete"),
            tr("char_field_delete_q").format(entry["title"]),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._field_rows = [r for r in self._field_rows if r["row"] is not row]
        self.fields_layout.removeWidget(row)
        row.deleteLater()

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
                    "title": r["title"],
                    "size": r["size"],
                    "text": r["text_edit"].toPlainText(),
                }
                for r in self._field_rows
            ],
        }
