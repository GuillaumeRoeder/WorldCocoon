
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
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr
from ..core.project import CHARACTER_FIELD_SIZES, new_id

LARGE_FIELD_HEIGHT = 120  # hauteur de la grande zone de texte d'un champ « grand » (comme la description)


class CharacterFieldDialog(QDialog):
    """Petite popup de création d'un champ libre : nom (ligne) + taille (combo Petit/Grand)."""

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
    """Fiche personnage éditable (avec scrollbar) : nom (ligne), âge (ligne), description (multi-lignes), sticker (combo),
    puis champs libres personnalisés (popup nom+taille à la création : petit = ligne, grand = grande zone,
    label + ✕ avec confirmation pour supprimer chaque champ)."""

    def __init__(self, character: dict, stickers: list | None = None, parent=None):
        """Construit le dialogue pré-rempli avec la fiche personnage (dict id/name/age/description/sticker/fields) et la liste des stickers du projet."""
        super().__init__(parent)
        self.setWindowTitle(tr("character_sheet"))
        self.setObjectName("character_dialog")  # police réduite (10 pt) via QSS
        self._field_rows: list = []  # [{fid, title, size, text_edit, row_widget}]
        layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        form = QFormLayout()
        self.firstname_edit = QLineEdit(character.get("firstname", character.get("name", "")))
        self.lastname_edit = QLineEdit(character.get("lastname", ""))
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
        form.addRow(tr("char_firstname"), self.firstname_edit)
        form.addRow(tr("char_lastname"), self.lastname_edit)
        form.addRow(tr("char_age"), self.age_edit)
        form.addRow(tr("char_description"), self.desc_edit)
        form.addRow(tr("char_sticker"), self.sticker_combo)
        content_layout.addLayout(form)

        self.fields_container = QWidget()
        self.fields_layout = QVBoxLayout(self.fields_container)
        self.fields_layout.setContentsMargins(0, 0, 0, 0)
        for field in character.get("fields", []):
            self._add_field_row(field)
        content_layout.addWidget(self.fields_container)
        self.btn_add_field = QPushButton(tr("char_field_add"))
        self.btn_add_field.clicked.connect(self._on_add_field)
        content_layout.addWidget(self.btn_add_field)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        content_layout.addWidget(buttons)
        scroll.setWidget(content)
        layout.addWidget(scroll)

    def _on_add_field(self) -> None:
        """Ouvre la petite popup (nom + taille) ; à la validation, ajoute le champ avec son label et son widget de texte."""
        dialog = CharacterFieldDialog(self)
        if dialog.exec() and dialog.name_edit.text().strip():
            name, size = dialog.values()
            self._add_field_row({"id": new_id(), "title": name, "size": size, "text": ""})

    def _add_field_row(self, field: dict) -> None:
        """Ajoute une ligne de champ libre : label du titre + widget de texte (ligne si petit, grande zone si grand) + ✕."""
        title = str(field.get("title") or "").strip() or tr("char_field_untitled")
        size = str(field.get("size") or "small")
        if size not in CHARACTER_FIELD_SIZES:
            size = "small"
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
        if size == "small":
            text_edit = QLineEdit(str(field.get("text") or ""))  # petit = champ ligne, comme le nom
        else:
            text_edit = QPlainTextEdit(str(field.get("text") or ""))  # grand = grande zone, comme la description
            text_edit.setMinimumHeight(LARGE_FIELD_HEIGHT)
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
            "firstname": self.firstname_edit.text().strip(),
            "lastname": self.lastname_edit.text().strip(),
            "age": self.age_edit.text().strip(),
            "description": self.desc_edit.toPlainText(),
            "sticker": self.sticker_combo.currentData(),
            "fields": [
                {
                    "id": r["fid"],
                    "title": r["title"],
                    "size": r["size"],
                    "text": r["text_edit"].toPlainText() if isinstance(r["text_edit"], QPlainTextEdit) else r["text_edit"].text(),
                }
                for r in self._field_rows
            ],
        }
