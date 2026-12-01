from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget

from ..core.backup import list_backups
from ..core.i18n import tr
from ..core.recents import load_recents


class HomePage(QWidget):
    newProjectRequested = Signal()
    openProjectRequested = Signal()
    openRecentRequested = Signal(str)
    openBackupRequested = Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.title_label = QLabel()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.title_label)
        self.btn_new = QPushButton()
        self.btn_new.clicked.connect(self.newProjectRequested)
        layout.addWidget(self.btn_new)
        self.btn_open = QPushButton()
        self.btn_open.clicked.connect(self.openProjectRequested)
        layout.addWidget(self.btn_open)
        self.recent_label = QLabel()
        layout.addWidget(self.recent_label)
        self.recent_list = QListWidget()
        self.recent_list.itemActivated.connect(self._on_recent_clicked)
        layout.addWidget(self.recent_list)
        self.backup_label = QLabel()
        layout.addWidget(self.backup_label)
        self.backup_list = QListWidget()
        self.backup_list.itemActivated.connect(self._on_backup_clicked)
        layout.addWidget(self.backup_list)
        layout.addStretch(1)
        self.retranslate()

    def retranslate(self):
        self.title_label.setText(tr("home_title"))
        self.btn_new.setText(tr("new_project"))
        self.btn_open.setText(tr("open_project"))
        self.recent_label.setText(tr("recent_projects"))
        self.backup_label.setText(tr("backups_section"))
        self.refresh()

    def refresh(self):
        self.recent_list.clear()
        self.backup_list.clear()
        recents = load_recents()
        if not recents:
            placeholder = QListWidgetItem(tr("no_recents"))
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
            self.recent_list.addItem(placeholder)
        for recent in recents:
            item = QListWidgetItem(f"{recent.get('name') or recent['path']} — {recent['path']}")
            item.setData(Qt.ItemDataRole.UserRole, recent["path"])
            self.recent_list.addItem(item)
            for entry in list_backups(recent["path"]):
                label = f"{recent.get('name') or '?'} ▸ {entry.get('label', entry['id'])} — {str(entry.get('created', ''))[:16]}"
                backup_item = QListWidgetItem(label)
                backup_item.setData(Qt.ItemDataRole.UserRole, (recent["path"], entry["id"]))
                self.backup_list.addItem(backup_item)

    def _on_recent_clicked(self, item):
        path = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(path, str):
            self.openRecentRequested.emit(path)

    def _on_backup_clicked(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(data, tuple):
            self.openBackupRequested.emit(data[0], data[1])
