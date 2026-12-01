from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

ROLE_ID = Qt.ItemDataRole.UserRole
ROLE_TYPE = Qt.ItemDataRole.UserRole + 1
ROLE_PARENT = Qt.ItemDataRole.UserRole + 2


class ProjectTree(QTreeWidget):
    orderChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderHidden(True)
        self.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self.setSelectionMode(QTreeWidget.SelectionMode.ExtendedSelection)

    def build(self, nodes, parent_item=None, parent_id=None):
        if parent_item is None:
            parent_item = self.invisibleRootItem()
        for node in nodes:
            item = QTreeWidgetItem(parent_item)
            item.setText(0, node.get("title") or "")
            item.setData(0, ROLE_ID, node["id"])
            item.setData(0, ROLE_TYPE, node.get("type"))
            item.setData(0, ROLE_PARENT, parent_id)
            self.build(node.get("children", []), item, node["id"])

    def dropEvent(self, event):
        super().dropEvent(event)
        self.orderChanged.emit()

    def collect_nodes(self, parent_item=None):
        if parent_item is None:
            items = [self.topLevelItem(i) for i in range(self.topLevelItemCount())]
        else:
            items = [parent_item.child(i) for i in range(parent_item.childCount())]
        nodes = []
        for item in items:
            nodes.append({
                "id": item.data(0, ROLE_ID),
                "type": item.data(0, ROLE_TYPE),
                "title": item.text(0),
                "children": self.collect_nodes(item),
            })
        return nodes
