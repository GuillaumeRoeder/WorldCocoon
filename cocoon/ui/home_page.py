"""Page d'accueil (tant qu'aucun projet n'est ouvert) : nouveau/ouvrir, projets récents, backups, suppression."""

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.backup import list_backups
from ..core.i18n import tr
from ..core.recents import load_recents


class HomePage(QWidget):
    """Écran d'accueil : création/ouverture de projet et liste des récents avec leurs backups."""

    newProjectRequested = Signal()
    openProjectRequested = Signal()
    openRecentRequested = Signal(str)
    openBackupRequested = Signal(str, str)
    deleteProjectRequested = Signal(str)

    def __init__(self, parent=None):
        """Construit la page (titre, boutons, liste des récents) et la traduit."""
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
        layout.addStretch(1)
        self.retranslate()

    def retranslate(self) -> None:
        """Met à jour les textes traduits et rafraîchit la liste des récents."""
        self.title_label.setText(tr("home_title"))
        self.btn_new.setText(tr("new_project"))
        self.btn_open.setText(tr("open_project"))
        self.recent_label.setText(tr("recent_projects"))
        self.refresh()

    def refresh(self) -> None:
        """Reconstruit la liste des projets récents (ligne = nom + chemin + label Backups + bouton ▸)."""
        self.recent_list.clear()
        recents = load_recents()
        if not recents:
            placeholder = QListWidgetItem(tr("no_recents"))
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
            self.recent_list.addItem(placeholder)
            return
        for recent in recents:
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, recent["path"])
            item.setSizeHint(QSize(0, 30))
            self.recent_list.addItem(item)
            row = QWidget()
            row.setProperty("recent_path", recent["path"])
            row.installEventFilter(self)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(6, 2, 6, 2)
            label = QLabel(f"{recent.get('name') or recent['path']} — {recent['path']}")
            row_layout.addWidget(label)
            row_layout.addStretch(1)
            entries = list_backups(recent["path"])
            backups_label = QLabel(tr("backups"))
            row_layout.addWidget(backups_label)
            btn = QToolButton()
            btn.setText("▸")
            btn.setEnabled(bool(entries))
            btn.setToolTip(tr("backups_of_project") if entries else tr("no_backups"))
            btn.clicked.connect(lambda checked=False, p=recent["path"], b=btn: self._on_backups_button(p, b))
            row_layout.addWidget(btn)
            self.recent_list.setItemWidget(item, row)

    def eventFilter(self, obj, event) -> bool:
        """Intercepte double-clic (ouverture) et clic droit (menu contextuel) sur une ligne de récent."""
        if event.type() == QEvent.Type.MouseButtonDblClick and obj.property("recent_path"):
            self.openRecentRequested.emit(obj.property("recent_path"))
            return True
        if event.type() == QEvent.Type.ContextMenu and obj.property("recent_path"):
            pos = event.globalPos() if isinstance(event, QContextMenuEvent) else None
            self._on_recent_context_menu(obj.property("recent_path"), obj, pos)
            return True
        return super().eventFilter(obj, event)

    def _on_recent_context_menu(self, path: str, row: QWidget, global_pos=None) -> None:
        """Menu contextuel d'une ligne de récent : « Supprimer ce projet… »."""
        menu = QMenu(self)
        action_delete = menu.addAction(tr("delete_project"))
        if global_pos is None:
            global_pos = row.mapToGlobal(QPoint(0, row.height()))
        chosen = menu.exec(global_pos)
        if chosen == action_delete:
            self.deleteProjectRequested.emit(path)

    def _on_backups_button(self, path: str, button: QToolButton) -> None:
        """Ouvre le menu des backups du projet (clic sur le bouton ▸ de la ligne)."""
        menu = QMenu(self)
        entries = list_backups(path)
        if not entries:
            action = menu.addAction(tr("no_backups"))
            action.setEnabled(False)
        for entry in entries:
            label = f"{entry.get('label', entry['id'])} — {str(entry.get('created', ''))[:16]}"
            action = menu.addAction(label)
            action.triggered.connect(
                lambda checked=False, e=entry, p=path: self.openBackupRequested.emit(p, e["id"])
            )
        menu.exec(button.mapToGlobal(QPoint(0, button.height())))

    def _on_recent_clicked(self, item: QListWidgetItem) -> None:
        """Émet openRecentRequested pour la ligne activée (double-clic)."""
        path = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(path, str):
            self.openRecentRequested.emit(path)
