"""Board visuel du projet (v1.7) : fenêtre dédiée avec canvas QGraphicsView/QGraphicsScene — on y dépose des
images (drag&drop depuis l'explorateur de fichiers ou bouton « Ajouter une image… »), déplaçables à la souris,
redimensionnables (boutons Taille ±), supprimables (clic droit / Suppr), zoom à la molette, fond uni ou
quadrillé. Les images sont copiées dans `board/` du cocon (100 % local)."""

from pathlib import Path

from PySide6.QtCore import Qt, QPointF, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QGraphicsItem,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QMenu,
    QToolButton,
    QVBoxLayout,
)

from ..core.i18n import tr
from ..core.project import Project

GRID_STEP = 24
ZOOM_FACTOR = 1.15
SCALE_FACTOR = 1.25
IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.gif *.bmp *.webp *.svg)"


class BoardItem(QGraphicsPixmapItem):
    """Image du board : déplaçable/sélectionnable, persistée (position) via le callback `on_geom`."""

    def __init__(self, entry: dict, pixmap: QPixmap, on_geom=None):
        """Crée l'item à partir d'une entrée {id, file, x, y, scale} et de son pixmap."""
        super().__init__(pixmap)
        self.entry_id = entry["id"]
        self._on_geom = on_geom
        self.setFlags(
            QGraphicsPixmapItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsPixmapItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsPixmapItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setScale(entry.get("scale", 1.0))
        self.setPos(entry.get("x", 0.0), entry.get("y", 0.0))

    def itemChange(self, change, value):
        """Persiste la nouvelle position quand l'item est déplacé à la souris."""
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and self._on_geom is not None:
            self._on_geom(self.entry_id, value.x(), value.y())
        return super().itemChange(change, value)


class BoardView(QGraphicsView):
    """Vue du canvas : accepte le drag&drop de fichiers image, zoom à la molette, fond uni ou quadrillé."""

    filesDropped = Signal(list)

    def __init__(self, scene: QGraphicsScene, parent=None):
        """Configure la vue : drops acceptés, rendu lissé, scène large pour déplacer librement."""
        super().__init__(scene, parent)
        self.setAcceptDrops(True)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self._grid = False
        scene.setSceneRect(-4000, -4000, 8000, 8000)

    def set_grid(self, enabled: bool) -> None:
        """Active/désactive le fond quadrillé."""
        self._grid = bool(enabled)
        self.viewport().update()

    def drawBackground(self, painter, rect) -> None:
        """Dessine le fond : uni (couleur fenêtre du thème) ou quadrillé (lignes tous les GRID_STEP)."""
        super().drawBackground(painter, rect)
        if not self._grid:
            return
        painter.setPen(QPen(QColor(128, 128, 128, 60), 1))
        left = int(rect.left()) // GRID_STEP * GRID_STEP
        top = int(rect.top()) // GRID_STEP * GRID_STEP
        x = left
        while x <= rect.right():
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            x += GRID_STEP
        y = top
        while y <= rect.bottom():
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            y += GRID_STEP

    def _has_image_urls(self, event) -> bool:
        """True si le drag contient au moins une URL de fichier local."""
        return event.mimeData().hasUrls() and any(u.isLocalFile() for u in event.mimeData().urls())

    def dragEnterEvent(self, event) -> None:
        """Accepte le drag de fichiers image depuis l'explorateur."""
        if self._has_image_urls(event):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        """Accepte le survol de fichiers image."""
        if self._has_image_urls(event):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event) -> None:
        """Dépose : émet filesDropped avec les chemins locaux d'images."""
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        paths = [p for p in paths if Path(p).suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg"}]
        if paths:
            self.filesDropped.emit(paths)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

    def wheelEvent(self, event) -> None:
        """Molette = zoom de la vue (avant/arrière selon le sens)."""
        factor = ZOOM_FACTOR if event.angleDelta().y() > 0 else 1 / ZOOM_FACTOR
        self.scale(factor, factor)


class BoardDialog(QDialog):
    """Fenêtre du board du projet : canvas + barre d'outils (ajouter, zoom, taille, fond, supprimer)."""

    changed = Signal()

    def __init__(self, project: Project, parent=None):
        """Construit le board du projet : barre d'outils + canvas, items chargés depuis project.json."""
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(tr("board_title").format(project.data.get("name", "")))
        self.resize(900, 640)
        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(4, 4, 4, 4)
        self.btn_add = QToolButton()
        self.btn_add.setText(tr("board_add_image"))
        self.btn_add.clicked.connect(self._ask_add_images)
        toolbar.addWidget(self.btn_add)
        toolbar.addSpacing(8)
        self.btn_zoom_in = QToolButton()
        self.btn_zoom_in.setText("🔍+")
        self.btn_zoom_in.setToolTip(tr("board_zoom_in"))
        self.btn_zoom_in.clicked.connect(lambda: self.view.scale(ZOOM_FACTOR, ZOOM_FACTOR))
        toolbar.addWidget(self.btn_zoom_in)
        self.btn_zoom_out = QToolButton()
        self.btn_zoom_out.setText("🔍−")
        self.btn_zoom_out.setToolTip(tr("board_zoom_out"))
        self.btn_zoom_out.clicked.connect(lambda: self.view.scale(1 / ZOOM_FACTOR, 1 / ZOOM_FACTOR))
        toolbar.addWidget(self.btn_zoom_out)
        toolbar.addSpacing(8)
        self.btn_bigger = QToolButton()
        self.btn_bigger.setText("⤢ +")
        self.btn_bigger.setToolTip(tr("board_scale_up"))
        self.btn_bigger.clicked.connect(lambda: self._scale_selected(SCALE_FACTOR))
        toolbar.addWidget(self.btn_bigger)
        self.btn_smaller = QToolButton()
        self.btn_smaller.setText("⤡ −")
        self.btn_smaller.setToolTip(tr("board_scale_down"))
        self.btn_smaller.clicked.connect(lambda: self._scale_selected(1 / SCALE_FACTOR))
        toolbar.addWidget(self.btn_smaller)
        toolbar.addSpacing(8)
        self.btn_delete = QToolButton()
        self.btn_delete.setText("✕")
        self.btn_delete.setToolTip(tr("board_delete"))
        self.btn_delete.clicked.connect(self._delete_selected)
        toolbar.addWidget(self.btn_delete)
        toolbar.addSpacing(8)
        self.bg_combo = QComboBox()
        self.bg_combo.addItem(tr("board_bg_solid"), "solid")
        self.bg_combo.addItem(tr("board_bg_grid"), "grid")
        self.bg_combo.currentIndexChanged.connect(self._on_bg_changed)
        toolbar.addWidget(self.bg_combo)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)
        self.scene = QGraphicsScene(self)
        self.view = BoardView(self.scene, self)
        self.view.filesDropped.connect(self.add_image_files)
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self._on_canvas_context_menu)
        layout.addWidget(self.view)
        self.reload()

    def reload(self) -> None:
        """Recrée tous les items du canvas depuis les entrées du board du projet."""
        self.scene.clear()
        for entry in self.project.list_board_images():
            pixmap = QPixmap(str(Path(self.project.root) / "board" / entry["file"]))
            if pixmap.isNull():
                continue
            item = BoardItem(entry, pixmap, on_geom=self._on_item_moved)
            self.scene.addItem(item)

    def add_image_files(self, paths: list) -> list:
        """Ajoute des images (chemins) au board : copie dans `board/`, item au canvas, persistance. Retourne les entrées."""
        entries = []
        for path in paths:
            entry = self.project.add_board_image(path)
            pixmap = QPixmap(str(Path(self.project.root) / "board" / entry["file"]))
            if not pixmap.isNull():
                item = BoardItem(entry, pixmap, on_geom=self._on_item_moved)
                item.setPos(40 + 24 * len(entries), 40 + 24 * len(entries))
                self.scene.addItem(item)
            entries.append(entry)
        if entries:
            self._sync_geom_all()
            self.changed.emit()
        return entries

    def _ask_add_images(self) -> None:
        """Sélecteur multi-fichiers d'images puis ajout au board."""
        paths, _ = QFileDialog.getOpenFileNames(self, tr("board_add_image"), "", IMAGE_FILTER)
        if paths:
            self.add_image_files(paths)

    def _on_item_moved(self, image_id: str, x: float, y: float) -> None:
        """Persiste la position d'un item déplacé à la souris."""
        self.project.set_board_image_geom(image_id, x=x, y=y)
        self.changed.emit()

    def _sync_geom_all(self) -> None:
        """Persiste la géométrie (position/échelle) de tous les items du canvas."""
        for item in self.scene.items():
            if isinstance(item, BoardItem):
                self.project.set_board_image_geom(item.entry_id, x=item.pos().x(), y=item.pos().y(), scale=item.scale())

    def _selected_item(self) -> BoardItem | None:
        """Retourne l'item du board actuellement sélectionné, sinon None."""
        for item in self.scene.selectedItems():
            if isinstance(item, BoardItem):
                return item
        return None

    def _scale_selected(self, factor: float) -> None:
        """Redimensionne l'item sélectionné (échelle × factor) et persiste."""
        item = self._selected_item()
        if item is None:
            return
        item.setScale(item.scale() * factor)
        self.project.set_board_image_geom(item.entry_id, scale=item.scale())
        self.changed.emit()

    def _delete_selected(self) -> None:
        """Supprime l'item sélectionné du board (fichier copié inclus) et du canvas."""
        item = self._selected_item()
        if item is None:
            return
        self.project.remove_board_image(item.entry_id)
        self.scene.removeItem(item)
        self.changed.emit()

    def _on_bg_changed(self, index: int) -> None:
        """Fond uni ou quadrillé selon le combo."""
        self.view.set_grid(self.bg_combo.itemData(index) == "grid")

    def _on_canvas_context_menu(self, pos) -> None:
        """Clic droit sur le canvas : si un item est sous le curseur, menu « Supprimer l'image »."""
        item = self.view.itemAt(pos)
        if not isinstance(item, BoardItem):
            return
        menu = QMenu(self)
        action_delete = menu.addAction(tr("board_delete"))
        if menu.exec(self.view.viewport().mapToGlobal(pos)) == action_delete:
            self.project.remove_board_image(item.entry_id)
            self.scene.removeItem(item)
            self.changed.emit()

    def keyPressEvent(self, event) -> None:
        """Suppr supprime l'image sélectionnée."""
        if event.key() == Qt.Key.Key_Delete:
            self._delete_selected()
            return
        super().keyPressEvent(event)
