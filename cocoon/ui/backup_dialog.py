"""Gestionnaire de backups : liste des freezes d'un projet, ouverture, création, écrasement, suppression, nouveau projet depuis un backup."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from ..core import backup, storage
from ..core.i18n import tr


class BackupDialog(QDialog):
    """Dialogue listant les backups d'un cocon avec actions (ouvrir / créer / écraser / supprimer / nouveau projet)."""

    openRequested = Signal(str)
    createProjectFromBackupRequested = Signal(str)

    def __init__(self, root: str | Path, parent=None, project=None):
        """Construit le dialogue pour le cocon `root` et remplit la liste.

        `project` (objet Project ouvert) sert à lire/persister les réglages de backup auto :
        sinon un save_all ultérieur écraserait project.json depuis la mémoire et perdrait le réglage."""
        super().__init__(parent)
        self.root = root
        self.project = project
        self.setWindowTitle(tr("backups_title"))
        layout = QVBoxLayout(self)
        layout.addWidget(self._build_auto_group())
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

    def _build_auto_group(self) -> QGroupBox:
        """Construit le panneau « Backups automatiques » (toutes les N sauvegardes, max auto) persisté dans project.json."""
        data = self.project.data if self.project is not None else (storage.load_project(self.root) or {})
        group = QGroupBox(tr("auto_backup_group"))
        form = QFormLayout(group)
        self.auto_check = QCheckBox(tr("auto_backup_enable"))
        every = self._as_int(data.get("auto_backup_every", 0), 0)
        self.auto_check.setChecked(every > 0)
        form.addRow(self.auto_check)
        self.every_spin = QSpinBox()
        self.every_spin.setRange(1, 1000)
        self.every_spin.setValue(every if every > 0 else 10)
        form.addRow(tr("auto_backup_every"), self.every_spin)
        self.max_spin = QSpinBox()
        self.max_spin.setRange(1, 100)
        self.max_spin.setValue(self._as_int(data.get("auto_backup_max", 5), 5))
        form.addRow(tr("auto_backup_max"), self.max_spin)
        self.auto_check.toggled.connect(self._save_auto_settings)
        self.every_spin.valueChanged.connect(self._save_auto_settings)
        self.max_spin.valueChanged.connect(self._save_auto_settings)
        self._sync_auto_widgets()
        self.auto_check.toggled.connect(self._sync_auto_widgets)
        return group

    @staticmethod
    def _as_int(value, default: int) -> int:
        """Convertit une valeur de project.json en int borné (default si illisible)."""
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    def _sync_auto_widgets(self) -> None:
        """Active/désactive les spin boxes selon la case « backups automatiques »."""
        enabled = self.auto_check.isChecked()
        self.every_spin.setEnabled(enabled)
        self.max_spin.setEnabled(enabled)

    def _save_auto_settings(self) -> None:
        """Persiste les réglages de backup auto (0 = désactivé si la case est décochée).

        Écrit via l'objet Project ouvert quand il y en a un (mémoire + disque, donc un save_all
        ultérieur ne perd pas le réglage et le backup auto se déclenche tout de suite)."""
        every = self.every_spin.value() if self.auto_check.isChecked() else 0
        max_auto = self.max_spin.value()
        if self.project is not None:
            self.project.data["auto_backup_every"] = every
            self.project.data["auto_backup_max"] = max_auto
            self.project.force_save()
            return
        data = storage.load_project(self.root)
        if data is None:
            return
        data["auto_backup_every"] = every
        data["auto_backup_max"] = max_auto
        storage.save_project(self.root, data)

    def refresh(self) -> None:
        """Reconstruit la liste des backups (label — date, id en UserRole) ; les backups auto sont marqués."""
        self.list.clear()
        for entry in backup.list_backups(self.root):
            tag = f"[{tr('auto_backup_tag')}] " if entry.get("auto") else ""
            label = f"{tag}{entry.get('label', entry['id'])} — {str(entry.get('created', ''))[:16]}"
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
