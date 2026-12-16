"""Panneau « Personnages » sous l'arborescence de gauche : liste des fiches (pastille de sticker + nom + âge,
boutons ▸/✕), ajout, ouverture de fiche, suppression avec confirmation, et clic droit pour poser un sticker."""

from PySide6.QtCore import Qt, QSize
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr
from ..core.project import Project
from .character_dialog import CharacterDialog
from .icons import head_icon
from .tree_widget import color_icon


class CharacterPanel(QWidget):
    """Liste des fiches personnages (pastille + nom/âge par ligne, ▸ ouvrir, ✕ supprimer) + bouton d'ajout + clic droit pour le sticker."""

    def __init__(self, parent=None):
        """Construit le panneau : en-tête « Personnages » + bouton ajouter, puis la liste (vide sans projet)."""
        super().__init__(parent)
        self.project: Project | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        header = QHBoxLayout()
        self.title_icon = QLabel()
        self.title_icon.setPixmap(head_icon(18).pixmap(QSize(18, 18)))
        header.addWidget(self.title_icon)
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
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)  # réorganiser par glisser-déposer
        self.list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.list.model().rowsMoved.connect(self._on_rows_moved)
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self._on_context_menu)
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

    def _stickers_map(self) -> dict:
        """Retourne {sticker_id: couleur} des stickers du projet courant (vide sans projet)."""
        if self.project is None:
            return {}
        return {s["id"]: s["color"] for s in self.project.list_stickers()}

    def _on_rows_moved(self, *args) -> None:
        """Après un drag&drop interne : persiste le nouvel ordre des personnages."""
        if self.project is None:
            return
        ids = [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())]
        self.project.reorder_characters(ids)

    def refresh(self) -> None:
        """Reconstruit la liste : une ligne par fiche (pastille du sticker + nom + âge, id en UserRole), ▸ et ✕ à droite."""
        self.list.clear()
        self.btn_add.setEnabled(self.project is not None)
        if self.project is None:
            return
        stickers = self._stickers_map()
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
            sticker_id = character.get("sticker")
            if sticker_id and sticker_id in stickers:
                dot = QLabel()
                dot.setPixmap(color_icon(stickers[sticker_id], 14).pixmap(QSize(14, 14)))
                row_layout.addWidget(dot)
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
        character = self.project.add_character(firstname=f"{tr('new_character')} {count}")
        self.refresh()
        if not self._open_sheet(character["id"]):
            self.project.remove_character(character["id"])
            self.refresh()

    def _open_sheet(self, cid: str) -> bool:
        """Ouvre la fiche du personnage (nom/âge/description/sticker) ; applique à l'acceptation. Retourne True si validé."""
        if self.project is None:
            return False
        character = self.project.get_character(cid)
        if character is None:
            return False
        dialog = CharacterDialog(character, self.project.list_stickers(), self)
        if dialog.exec():
            fields = dialog.apply()
            self.project.update_character(cid, fields["firstname"], fields["lastname"], fields["age"], fields["description"], fields.get("sticker"))
            self.project.set_character_fields(cid, fields.get("fields", []))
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

    def _build_context_menu(self, item: QListWidgetItem) -> QMenu:
        """Construit le menu contextuel d'une ligne personnage (non modal, testable) : sous-menu « Sticker ▸ »."""
        menu = QMenu(self)
        cid = item.data(Qt.ItemDataRole.UserRole)
        character = self.project.get_character(cid) if self.project is not None else None
        sticker_menu = menu.addMenu(tr("sticker_menu"))
        current = character.get("sticker") if character else None
        action_none = sticker_menu.addAction(tr("no_sticker"))
        action_none.setCheckable(True)
        action_none.setChecked(current is None)
        action_none.setData(None)
        for sticker in self.project.list_stickers() if self.project is not None else []:
            action = sticker_menu.addAction(color_icon(sticker["color"]), sticker.get("label") or sticker["color"])
            action.setCheckable(True)
            action.setChecked(current == sticker["id"])
            action.setData(sticker["id"])
        return menu

    def _on_context_menu(self, pos) -> None:
        """Clic droit sur une ligne personnage : ouvre le menu des stickers et applique le choix."""
        if self.project is None:
            return
        item = self.list.itemAt(pos)
        if item is None:
            return
        cid = item.data(Qt.ItemDataRole.UserRole)
        if self.project.get_character(cid) is None:
            return
        menu = self._build_context_menu(item)
        chosen = menu.exec(self.list.viewport().mapToGlobal(pos))
        if chosen is not None and chosen.isCheckable():
            self.project.set_character_sticker(cid, chosen.data())
            self.refresh()
