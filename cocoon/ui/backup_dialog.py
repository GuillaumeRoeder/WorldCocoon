"""Gestionnaire de backups : liste des freezes d'un projet, ouverture, création, écrasement, suppression, nouveau projet depuis un backup."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from ..core import backup, storage
from ..core.i18n import tr


class BackupDialog(QDialog):
    """Dialogue listant les backups d'un cocon avec actions (ouvrir / créer / écraser / supprimer / nouveau projet)."""

    openRequested = Signal(str)
    createProjectFromBackupRequested = Signal(str)

    def __init__(self, root: str | Path, parent=None):
        """Construit le dialogue pour le cocon `root` et remplit la liste."""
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
        self.btn_new_project = QPushButton(tr("new_project_from_backup"))
        self.btn_new_project.clicked.connect(self._on_new_project_from_backup)
        self.btn_close = QPushButton(tr("close"))
        self.btn_close.clicked.connect(self.accept)
        buttons.addWidget(self.btn_open)
        buttons.addWidget(self.btn_new)
        buttons.addWidget(self.btn_new_project)
        buttons.addWidget(self.btn_close)
        layout.addLayout(buttons)
        self.refresh()

    def refresh(self) -> None:
        """Reconstruit la liste des backups (label — date, id en UserRole)."""
        self.list.clear()
        for entry in backup.list_backups(self.root):
            label = f"{entry.get('label', entry['id'])} — {str(entry.get('created', ''))[:16]}"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, entry["id"])
            self.list.addItem(item)

    def _current_id(self) -> str | None:
        """Retourne l'id du backup sélectionné, ou None."""
        item = self.list.currentItem()
        if item is None:
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def _on_open(self) -> None:
        """Émet openRequested pour le backup sélectionné puis ferme le dialogue."""
        bid = self._current_id()
        if bid:
            self.openRequested.emit(bid)
            self.accept()

    def _on_new(self) -> None:
        """Crée un nouveau backup (label demandé) puis rafraîchit la liste."""
        label, ok = QInputDialog.getText(self, tr("new_backup"), tr("backup_label"))
        if ok:
            backup.create_backup(self.root, label.strip())
            self.refresh()

    def _on_new_project_from_backup(self) -> None:
        """Crée un nouveau projet copié depuis le backup sélectionné (dossier vide choisi)."""
        bid = self._current_id()
        if not bid:
            return
        folder = QFileDialog.getExistingDirectory(self, tr("choose_folder"), options=QFileDialog.Option.DontUseNativeDialog)
        if not folder:
            return
        if storage.project_file(folder).exists():
            QMessageBox.warning(self, tr("app_title"), tr("project_exists"))
            return
        dest = backup.create_project_from_backup(self.root, bid, folder)
        if dest:
            self.createProjectFromBackupRequested.emit(dest)
            self.accept()

    def _on_context_menu(self, pos) -> None:
        """Menu contextuel d'un backup : écraser (avec nouveau label) ou supprimer."""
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
