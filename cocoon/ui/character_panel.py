"""Panneau « Personnages » sous l'arborescence de gauche : liste des fiches personnages du projet, ajout, ouverture de fiche, suppression avec confirmation."""

from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr
from ..core.project import Project
from .character_dialog import CharacterDialog


class CharacterPanel(QWidget):
    """Liste des fiches personnages (nom + âge par ligne, bouton ▸ pour ouvrir la fiche, ✕ pour supprimer) + bouton d'ajout."""

    def __init__(self, parent=None):
        """Construit le panneau : en-tête « Personnages » + bouton ajouter, puis la liste (vide sans projet)."""
        super().__init__(parent)
        self.project: Project | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        header = QHBoxLayout()
        self.title_label = QLabel()
        self.title_label.setObjectName("characters_title")
        header.addWidget(self.title_label)
        header.addStretch(1)
        self.btn_add = QPushButton()
        self.btn_add.setObjectName("add_character")
        self.btn_add.clicked.connect(self._on_add)
        header.addWidget(self.btn_add)
        layout.addLayout(header)
        self.list = QListWidget()
        self.list.setObjectName("character_list")
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        layout.addWidget(self.list)
        self.retranslate()
        self.refresh()

    def retranslate(self) -> None:
        """Met à jour les textes traduits (titre + bouton d'ajout)."""
        self.title_label.setText(tr("characters"))
        self.btn_add.setText(tr("add_character"))

    def set_project(self, project: Project | None) -> None:
        """Définit le projet courant (None = aucun) et rafraîchit la liste."""
        self.project = project
        self.refresh()

    def refresh(self) -> None:
        """Reconstruit la liste : une ligne par fiche (nom + âge, id en UserRole), bouton ▸ (ouvrir) et ✕ (supprimer) à droite."""
        self.list.clear()
        self.btn_add.setEnabled(self.project is not None)
        if self.project is None:
            return
        characters = self.project.list_characters()
        if not characters:
            placeholder = QListWidgetItem(tr("no_characters"))
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
            self.list.addItem(placeholder)
            return
        for character in characters:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, character["id"])
            item.setSizeHint(QSize(0, 40))
            self.list.addItem(item)
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(8, 4, 4, 4)
            name = character.get("name", "") or "?"
            age = character.get("age", "")
            label = QLabel(f"{name} ({age})" if age else name)
            label.setObjectName("character_name")
            row_layout.addWidget(label)
            row_layout.addStretch(1)
            btn_open = QToolButton()
            btn_open.setText("▸")
            btn_open.setToolTip(tr("open_sheet"))
            btn_open.clicked.connect(lambda checked=False, cid=character["id"]: self._open_sheet(cid))
            row_layout.addWidget(btn_open)
            btn_del = QToolButton()
            btn_del.setText("✕")
            btn_del.setToolTip(tr("delete"))
            btn_del.clicked.connect(
                lambda checked=False, cid=character["id"], nm=name: self._on_delete(cid, nm)
            )
            row_layout.addWidget(btn_del)
            self.list.setItemWidget(item, row)

    def _on_add(self) -> None:
        """Ajoute une fiche personnage (nom par défaut) puis ouvre sa fiche ; si le dialogue est annulé, la fiche est supprimée."""
        if self.project is None:
            return
        count = len(self.project.list_characters()) + 1
        character = self.project.add_character(name=f"{tr('new_character')} {count}")
        self.refresh()
        if not self._open_sheet(character["id"]):
            self.project.remove_character(character["id"])
            self.refresh()

    def _open_sheet(self, cid: str) -> bool:
        """Ouvre la fiche du personnage (dialogue nom/âge/description) ; applique à l'acceptation. Retourne True si validé."""
        if self.project is None:
            return False
        character = self.project.get_character(cid)
        if character is None:
            return False
        dialog = CharacterDialog(character, self)
        if dialog.exec():
            fields = dialog.apply()
            self.project.update_character(cid, fields["name"], fields["age"], fields["description"])
            self.refresh()
            return True
        return False

    def _on_delete(self, cid: str, name: str) -> None:
        """Supprime une fiche personnage après popup de confirmation (bouton par défaut = Non)."""
        if self.project is None:
            return
        answer = QMessageBox.question(
            self,
            tr("characters"),
            tr("delete_character_q").format(name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.project.remove_character(cid)
            self.refresh()
