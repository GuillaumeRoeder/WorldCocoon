"""Gestionnaire de stickers : ajout (sélecteur + nom), édition (couleur + nom, répercutée sur les nodes via l'id) et suppression en cascade."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QVBoxLayout,
)

from ..core.i18n import tr
from ..core.project import Project
from .tree_widget import color_icon


class StickerDialog(QDialog):
    """Dialogue listant les stickers du projet (pastille + label), avec ajout et suppression contextuelle."""

    changed = Signal()

    def __init__(self, project: Project, parent=None):
        """Construit le dialogue pour le projet donné et remplit la liste des stickers."""
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(tr("stickers_title"))
        layout = QVBoxLayout(self)
        self.list = QListWidget()
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self._on_context_menu)
        layout.addWidget(self.list)
        buttons = QHBoxLayout()
        self.btn_add = QPushButton(tr("add_sticker_color"))
        self.btn_add.clicked.connect(self._on_add)
        self.btn_close = QPushButton(tr("close"))
        self.btn_close.clicked.connect(self.accept)
        buttons.addWidget(self.btn_add)
        buttons.addWidget(self.btn_close)
        layout.addLayout(buttons)
        self.refresh()

    def refresh(self) -> None:
        """Reconstruit la liste des stickers (icône couleur + label, id en UserRole)."""
        self.list.clear()
        for sticker in self.project.list_stickers():
            item = QListWidgetItem(sticker.get("label") or sticker["color"])
            item.setIcon(color_icon(sticker["color"]))
            item.setData(Qt.ItemDataRole.UserRole, sticker["id"])
            self.list.addItem(item)

    def _on_add(self) -> None:
        """Ajoute un sticker : couleur choisie au sélecteur, puis nom (défaut = code couleur)."""
        color = QColorDialog.getColor(parent=self)
        if not color.isValid():
            return
        label, ok = QInputDialog.getText(self, tr("add_sticker_color"), tr("sticker_label"), text=color.name())
        if not ok:
            return
        self.project.add_sticker(color.name(), label.strip() or color.name())
        self.refresh()
        self.changed.emit()

    def _find_sticker(self, sticker_id: str) -> dict | None:
        """Retourne le dict du sticker d'id donné, ou None."""
        return next((s for s in self.project.list_stickers() if s["id"] == sticker_id), None)

    def _change_color(self, sticker_id: str) -> None:
        """Change uniquement la couleur d'un sticker (sélecteur de couleur) ; les nodes assignés suivent car ils stockent l'id."""
        sticker = self._find_sticker(sticker_id)
        if sticker is None:
            return
        color = QColorDialog.getColor(QColor(sticker.get("color", "#ffffff")), parent=self)
        if not color.isValid():
            return
        self.project.update_sticker(sticker_id, color.name(), sticker.get("label", ""))
        self.refresh()
        self.changed.emit()

    def _rename_sticker(self, sticker_id: str) -> None:
        """Renomme uniquement un sticker (champ nom, défaut = code couleur)."""
        sticker = self._find_sticker(sticker_id)
        if sticker is None:
            return
        label, ok = QInputDialog.getText(self, tr("sticker_rename"), tr("sticker_label"), text=sticker.get("label", ""))
        if not ok:
            return
        self.project.update_sticker(sticker_id, sticker.get("color", "#ffffff"), label.strip() or sticker.get("color", "#ffffff"))
        self.refresh()
        self.changed.emit()

    def _on_context_menu(self, pos) -> None:
        """Menu contextuel d'un sticker : « Changer la couleur… », « Renommer… », ou suppression (retiré de tous les nodes)."""
        item = self.list.itemAt(pos)
        if item is None:
            return
        bid = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu(self)
        action_color = menu.addAction(tr("sticker_change_color"))
        action_rename = menu.addAction(tr("sticker_rename"))
        menu.addSeparator()
        action_delete = menu.addAction(tr("delete_sticker"))
        chosen = menu.exec(self.list.viewport().mapToGlobal(pos))
        if chosen == action_color:
            self._change_color(bid)
        elif chosen == action_rename:
            self._rename_sticker(bid)
        elif chosen == action_delete:
            self.project.remove_sticker(bid)
            self.refresh()
            self.changed.emit()
