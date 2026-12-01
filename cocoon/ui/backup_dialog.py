from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QVBoxLayout,
)

from ..core import backup
from ..core.i18n import tr


class BackupDialog(QDialog):
    openRequested = Signal(str)

    def __init__(self, root, parent=None):
        super().__init__(parent)
        self.root = root
        self.setWindowTitle(tr("backups_title"))
        layout = QVBoxLayout(self)
        self.list = QListWidget()
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self._on_context_menu)
        layout.addWidget(self.list)
        buttons = QHBoxLayout()
        self.btn_open = QPushButton(tr("open"))
        self.btn_open.clicked.connect(self._on_open)
        self.btn_new = QPushButton(tr("new_backup"))
        self.btn_new.clicked.connect(self._on_new)
        self.btn_close = QPushButton(tr("close"))
        self.btn_close.clicked.connect(self.accept)
        buttons.addWidget(self.btn_open)
        buttons.addWidget(self.btn_new)
        buttons.addWidget(self.btn_close)
        layout.addLayout(buttons)
        self.refresh()

    def refresh(self):
        self.list.clear()
        for entry in backup.list_backups(self.root):
            label = f"{entry.get('label', entry['id'])} — {str(entry.get('created', ''))[:16]}"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, entry["id"])
            self.list.addItem(item)

    def _current_id(self):
        item = self.list.currentItem()
        if item is None:
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def _on_open(self):
        bid = self._current_id()
        if bid:
            self.openRequested.emit(bid)
            self.accept()

    def _on_new(self):
        label, ok = QInputDialog.getText(self, tr("new_backup"), tr("backup_label"))
        if ok:
            backup.create_backup(self.root, label.strip())
            self.refresh()

    def _on_context_menu(self, pos):
        item = self.list.itemAt(pos)
        if item is None:
            return
        bid = item.data(Qt.ItemDataRole.UserRole)
        menu = QMenu(self)
        action_override = menu.addAction(tr("override_backup"))
        action_delete = menu.addAction(tr("delete_backup"))
        chosen = menu.exec(self.list.viewport().mapToGlobal(pos))
        if chosen == action_override:
            current_label = item.text(0).split(" — ")[0]
            label, ok = QInputDialog.getText(self, tr("override_backup"), tr("backup_label"), text=current_label)
            if ok:
                backup.override_backup(self.root, bid, label.strip())
                self.refresh()
        elif chosen == action_delete:
            backup.delete_backup(self.root, bid)
            self.refresh()
