"""Page d'accueil (tant qu'aucun projet n'est ouvert), façon « welcome » de VS Code : fond = forêt de nuit enchantée (resources/images/home_bg.png) en transparence teinté du thème, contenu centré dans un panneau, gros boutons d'action, liste de récents soignée."""

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QColor, QContextMenuEvent, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (
    QGraphicsBlurEffect,
    QGraphicsScene,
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
from .icons import HOME_BG_PATH

HOME_BG_OPACITY = 0.75
"""Opacité du paysage de fond (statique, bien visible ; le voile du thème adoucit légèrement)."""

HOME_BG_BLUR_RADIUS = 6.0
"""Rayon du flou appliqué au paysage de fond (rendu « flouté » derrière le panneau central)."""

HOME_BG_TINT_ALPHA = 30
"""Voile de la couleur de fenêtre du thème posé sur le paysage (l'adapte au thème clair/sombre)."""


class HomePage(QWidget):
    """Écran d'accueil : création/ouverture de projet (boutons centrés) et liste des récents (gros titres + chemin, backups, suppression)."""

    newProjectRequested = Signal()
    openProjectRequested = Signal()
    openRecentRequested = Signal(str)
    openBackupRequested = Signal(str, str)
    deleteProjectRequested = Signal(str)

    def __init__(self, parent=None):
        """Construit la page centrée : titre, boutons « Nouveau projet… / Ouvrir un projet… », puis la liste des récents."""
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 48, 48, 48)
        layout.addStretch(1)
        self.title_label = QLabel()
        self.title_label.setObjectName("home_title")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.title_label)
        layout.addSpacing(24)

        self.panel = QWidget()
        self.panel.setObjectName("home_panel")
        self.panel.setMaximumWidth(640)
        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(16, 16, 16, 16)

        container = QWidget()
        container.setObjectName("home_container")
        container.setMaximumWidth(560)
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        self.btn_new = QPushButton()
        self.btn_new.setObjectName("home_action")
        self.btn_new.setMinimumHeight(40)
        self.btn_new.clicked.connect(self.newProjectRequested)
        container_layout.addWidget(self.btn_new)
        self.btn_open = QPushButton()
        self.btn_open.setObjectName("home_action")
        self.btn_open.setMinimumHeight(40)
        self.btn_open.clicked.connect(self.openProjectRequested)
        container_layout.addWidget(self.btn_open)
        panel_layout.addWidget(container, alignment=Qt.AlignmentFlag.AlignHCenter)
        panel_layout.addSpacing(24)

        self.recent_label = QLabel()
        self.recent_label.setObjectName("recent_label")
        panel_layout.addWidget(self.recent_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.recent_list = QListWidget()
        self.recent_list.setObjectName("recent_list")
        self.recent_list.setMaximumWidth(720)
        self.recent_list.itemActivated.connect(self._on_recent_clicked)
        self._list_viewport = self.recent_list.viewport()
        self._list_viewport.installEventFilter(self)
        panel_layout.addWidget(self.recent_list, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.panel, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch(2)
        self._bg_cache: QPixmap | None = None
        self.retranslate()

    def _background_pixmap(self) -> QPixmap | None:
        """Retourne le paysage de fond mis à l'échelle du widget (cover) puis flouté (QGraphicsBlurEffect), mis en cache ; None si le fichier est absent."""
        if not HOME_BG_PATH.exists():
            return None
        if self._bg_cache is None or self._bg_cache.size() != self.size():
            base = QPixmap(str(HOME_BG_PATH))
            scaled = base.scaled(
                self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation
            )
            scene = QGraphicsScene()
            item = scene.addPixmap(scaled)
            blur = QGraphicsBlurEffect()
            blur.setBlurRadius(HOME_BG_BLUR_RADIUS)
            item.setGraphicsEffect(blur)
            out = QPixmap(scaled.size())
            out.fill(Qt.GlobalColor.transparent)
            painter = QPainter(out)
            scene.render(painter)
            painter.end()
            self._bg_cache = out
        return self._bg_cache

    def paintEvent(self, event) -> None:
        """Peint le fond : couleur de fenêtre du thème, puis le paysage en transparence (HOME_BG_OPACITY) voilé de la couleur du thème (HOME_BG_TINT_ALPHA) — le tout derrière les widgets enfants."""
        super().paintEvent(event)
        pix = self._background_pixmap()
        painter = QPainter(self)
        window_color = self.palette().color(QPalette.ColorRole.Window)
        painter.fillRect(self.rect(), window_color)
        if pix is not None:
            painter.setOpacity(HOME_BG_OPACITY)
            painter.drawPixmap(self.rect(), pix)
            painter.setOpacity(1.0)
            tint = QColor(window_color)
            tint.setAlpha(HOME_BG_TINT_ALPHA)
            painter.fillRect(self.rect(), tint)
        painter.end()

    def resizeEvent(self, event) -> None:
        """Invalide le cache du fond quand la page est redimensionnée."""
        super().resizeEvent(event)
        self._bg_cache = None

    def mousePressEvent(self, event) -> None:
        """Clic hors de la liste des récents (fond de la page, « à côté ») : désélectionne le projet courant."""
        pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
        if not self.recent_list.geometry().contains(pos):
            self.recent_list.clearSelection()
            self.recent_list.setCurrentRow(-1)
        super().mousePressEvent(event)

    def retranslate(self) -> None:
        """Met à jour les textes traduits et rafraîchit la liste des récents."""
        self.title_label.setText(tr("home_title"))
        self.btn_new.setText(tr("new_project"))
        self.btn_open.setText(tr("open_project"))
        self.recent_label.setText(tr("recent_projects"))
        self.refresh()

    def refresh(self) -> None:
        """Reconstruit la liste des projets récents : ligne = gros titre du projet + chemin en petit, label Backups + bouton ▸ à droite."""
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
            item.setSizeHint(QSize(0, 52))
            self.recent_list.addItem(item)
            row = QWidget()
            row.setProperty("recent_path", recent["path"])
            row.installEventFilter(self)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(10, 6, 10, 6)
            texts = QVBoxLayout()
            texts.setContentsMargins(0, 0, 0, 0)
            name_label = QLabel(recent.get("name") or recent["path"])
            name_label.setObjectName("recent_name")
            texts.addWidget(name_label)
            path_label = QLabel(recent["path"])
            path_label.setObjectName("recent_path_label")
            texts.addWidget(path_label)
            row_layout.addLayout(texts)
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
        """Intercepte le clic dans le vide de la liste (désélectionne le projet), le double-clic (ouverture) et le clic droit (menu) sur une ligne de récent."""
        if obj is self._list_viewport and event.type() == QEvent.Type.MouseButtonPress:
            pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
            if self.recent_list.itemAt(pos) is None:
                self.recent_list.clearSelection()
                self.recent_list.setCurrentRow(-1)
            return False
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
