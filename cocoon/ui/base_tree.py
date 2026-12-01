from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

ROLE_ID = Qt.ItemDataRole.UserRole
ROLE_TYPE = Qt.ItemDataRole.UserRole + 1
ROLE_PARENT = Qt.ItemDataRole.UserRole + 2
ROLE_STICKER = Qt.ItemDataRole.UserRole + 3
ROLE_CONTENT = Qt.ItemDataRole.UserRole + 4

TRASH_ID = "__trash__"


def color_icon(hex_color, size=14):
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
    orderChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderHidden(True)
        self.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)

    def build(self, nodes, parent_item=None, parent_id=None, stickers=None):
        stickers = stickers or {}
        if parent_item is None:
            parent_item = self.invisibleRootItem()
        for node in nodes:
            item = QTreeWidgetItem(parent_item)
            item.setText(0, node.get("title") or "")
            item.setData(0, ROLE_ID, node["id"])
            item.setData(0, ROLE_TYPE, node.get("type"))
            item.setData(0, ROLE_PARENT, parent_id)
            item.setData(0, ROLE_STICKER, node.get("sticker"))
            if "content" in node:
                item.setData(0, ROLE_CONTENT, node["content"])
            sticker_id = node.get("sticker")
            if sticker_id and sticker_id in stickers:
                item.setIcon(0, color_icon(stickers[sticker_id]))
            self.build(node.get("children", []), item, node["id"], stickers)

    def build_with_trash(self, nodes, trash, trash_title, stickers=None):
        self.build(nodes, stickers=stickers)
        if trash:
            trash_item = QTreeWidgetItem(self.invisibleRootItem())
            trash_item.setText(0, "🗑 " + trash_title)
            trash_item.setData(0, ROLE_ID, TRASH_ID)
            trash_item.setData(0, ROLE_TYPE, "trash")
            self.build(trash, trash_item, TRASH_ID, stickers)

    def dropEvent(self, event):
        super().dropEvent(event)
        self.orderChanged.emit()

    def node_from_item(self, item):
        return {
            "id": item.data(0, ROLE_ID),
            "type": item.data(0, ROLE_TYPE),
            "title": item.text(0),
            "sticker": item.data(0, ROLE_STICKER),
            "children": self.collect_nodes(item),
        }

    def collect_nodes(self, parent_item=None):
        if parent_item is None:
            items = [self.topLevelItem(i) for i in range(self.topLevelItemCount())]
        else:
            items = [parent_item.child(i) for i in range(parent_item.childCount())]
        return [self.node_from_item(item) for item in items]

    def collect_with_trash(self):
        nodes, trash = [], []
        for index in range(self.topLevelItemCount()):
            item = self.topLevelItem(index)
            if item.data(0, ROLE_TYPE) == "trash":
                trash = self.collect_nodes(item)
            else:
                nodes.append(self.node_from_item(item))
        return nodes, trash

    def find_item(self, item_id, parent_item=None):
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

    def is_in_trash(self, item):
        while item is not None:
            if item.data(0, ROLE_TYPE) == "trash":
                return True
            item = item.parent()
        return False
