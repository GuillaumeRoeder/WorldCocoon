from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

ROLE_ID = Qt.ItemDataRole.UserRole
ROLE_TYPE = Qt.ItemDataRole.UserRole + 1


class ProjectTree(QTreeWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderHidden(True)
        self.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self.setSelectionMode(QTreeWidget.SelectionMode.SingleSelection)

    def build(self, nodes, parent_item=None):
        if parent_item is None:
            parent_item = self.invisibleRootItem()
        for node in nodes:
            item = QTreeWidgetItem(parent_item)
            item.setText(0, node.get("title") or "")
            item.setData(0, ROLE_ID, node["id"])
            item.setData(0, ROLE_TYPE, node.get("type"))
            if node.get("type") == "folder":
                self.build(node.get("children", []), item)
