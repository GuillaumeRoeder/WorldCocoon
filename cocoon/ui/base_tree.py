"""Classe mère des arborescences (projet + wiki) : rôles de données, construction avec corbeille, collecte, recherche."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

ROLE_ID = Qt.ItemDataRole.UserRole
ROLE_TYPE = Qt.ItemDataRole.UserRole + 1
ROLE_PARENT = Qt.ItemDataRole.UserRole + 2
ROLE_STICKER = Qt.ItemDataRole.UserRole + 3
ROLE_CONTENT = Qt.ItemDataRole.UserRole + 4
ROLE_ROOT = Qt.ItemDataRole.UserRole + 5

TRASH_ID = "__trash__"


def color_icon(hex_color: str, size: int = 14) -> QIcon:
    """Dessine une pastille colorée (icône de sticker) à partir d'une couleur hex."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(hex_color))
    painter.drawRoundedRect(0, 0, size, size, 4, 4)
    painter.end()
    return QIcon(pixmap)


class BaseTree(QTreeWidget):
    """QTreeWidget de base pour les arbres de nodes : drag&drop interne persisté via le signal orderChanged."""

    orderChanged = Signal()

    def __init__(self, parent=None):
        """Configure l'arbre : en-tête caché, drag&drop interne, sélection multiple."""
        super().__init__(parent)
        self.setHeaderHidden(True)
        self.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)

    def build(self, nodes: list, parent_item=None, parent_id: str | None = None, stickers: dict | None = None) -> None:
        """Construit récursivement les items de l'arbre depuis la liste de nodes (avec pastilles de stickers)."""
        stickers = stickers or {}
        if parent_item is None:
            parent_item = self.invisibleRootItem()
        for node in nodes:
            item = QTreeWidgetItem(parent_item)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)  # double-clic = renommage inline
            item.setText(0, node.get("title") or "")
            item.setData(0, ROLE_ID, node["id"])
            item.setData(0, ROLE_TYPE, node.get("type"))
            item.setData(0, ROLE_PARENT, parent_id)
            item.setData(0, ROLE_STICKER, node.get("sticker"))
            if node.get("root"):
                item.setData(0, ROLE_ROOT, True)
            if "content" in node:
                item.setData(0, ROLE_CONTENT, node["content"])
            sticker_id = node.get("sticker")
            if sticker_id and sticker_id in stickers:
                item.setIcon(0, color_icon(stickers[sticker_id]))
            self.build(node.get("children", []), item, node["id"], stickers)

    def build_with_trash(self, nodes: list, trash: list, trash_title: str, stickers: dict | None = None) -> None:
        """Construit l'arbre puis ajoute TOUJOURS la corbeille (item racine « 🗑 trash », même vide) : elle reste au niveau de la racine, non supprimable, sans sticker, sans parent."""
        self.build(nodes, stickers=stickers)
        trash_item = QTreeWidgetItem(self.invisibleRootItem())
        trash_item.setText(0, "🗑 " + trash_title)
        trash_item.setData(0, ROLE_ID, TRASH_ID)
        trash_item.setData(0, ROLE_TYPE, "trash")
        self.build(trash, trash_item, TRASH_ID, stickers)
        # la corbeille reste TOUJOURS le dernier item racine, donc EN BAS de l'arbre
        idx = self.indexOfTopLevelItem(trash_item)
        if idx >= 0:
            self.takeTopLevelItem(idx)
            self.addTopLevelItem(trash_item)

    def dropEvent(self, event) -> None:
        """Après un glisser-déposer interne, émet orderChanged pour persister le nouvel ordre."""
        super().dropEvent(event)
        self.orderChanged.emit()

    def node_from_item(self, item: QTreeWidgetItem) -> dict:
        """Convertit un item (et ses enfants) en dict de node."""
        node = {
            "id": item.data(0, ROLE_ID),
            "type": item.data(0, ROLE_TYPE),
            "title": item.text(0),
            "sticker": item.data(0, ROLE_STICKER),
            "children": self.collect_nodes(item),
        }
        if item.data(0, ROLE_ROOT):
            node["root"] = True
        return node

    def collect_nodes(self, parent_item=None) -> list:
        """Collecte les dicts de tous les items sous parent_item (ou racine)."""
        if parent_item is None:
            items = [self.topLevelItem(i) for i in range(self.topLevelItemCount())]
        else:
            items = [parent_item.child(i) for i in range(parent_item.childCount())]
        return [self.node_from_item(item) for item in items]

    def collect_with_trash(self) -> tuple:
        """Retourne (nodes, trash) : les items racine hors corbeille, puis le contenu de la corbeille."""
        nodes, trash = [], []
        for index in range(self.topLevelItemCount()):
            item = self.topLevelItem(index)
            if item.data(0, ROLE_TYPE) == "trash":
                trash = self.collect_nodes(item)
            else:
                nodes.append(self.node_from_item(item))
        return nodes, trash

    def find_item(self, item_id: str, parent_item=None) -> QTreeWidgetItem | None:
        """Recherche récursivement l'item portant l'id donné ; None si absent."""
        if parent_item is None:
            items = [self.topLevelItem(i) for i in range(self.topLevelItemCount())]
        else:
            items = [parent_item.child(i) for i in range(parent_item.childCount())]
        for item in items:
            if item.data(0, ROLE_ID) == item_id:
                return item
            found = self.find_item(item_id, item)
            if found is not None:
                return found
        return None

    def is_in_trash(self, item: QTreeWidgetItem | None) -> bool:
        """True si l'item (ou l'un de ses parents) est dans la corbeille."""
        while item is not None:
            if item.data(0, ROLE_TYPE) == "trash":
                return True
            item = item.parent()
        return False
