"""Board visuel du projet (v1.7) : fenêtre dédiée avec canvas QGraphicsView/QGraphicsScene — on y dépose des
images (drag&drop depuis l'explorateur de fichiers ou bouton « Ajouter une image… »), déplaçables à la souris,
redimensionnables (boutons Taille ±), supprimables (clic droit / Suppr), zoom à la molette, fond uni ou
quadrillé. Les images sont copiées dans `board/` du cocon (100 % local)."""

import time
from pathlib import Path

from PySide6.QtCore import Qt, QPointF, QRectF, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QKeySequence, QPainter, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QGraphicsItem,
    QGraphicsPixmapItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QHBoxLayout,
    QInputDialog,
    QMenu,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core import board as board_core
from ..core.i18n import tr
from ..core.project import Project
from .icons import frame_icon, image_icon, line_dashed_icon, line_solid_icon, text_icon
from .tree_widget import color_icon

GRID_STEP = 24
ZOOM_FACTOR = 1.15
SCALE_FACTOR = 1.25
FRAME_MARGIN = 32.0  # marge intérieure des cadres autour de leur contenu
IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.gif *.bmp *.webp *.svg)"


def _pan_view(item):
    """Retourne la BoardView de la scène de l'item, sinon None."""
    views = item.scene().views() if item.scene() is not None else []
    return views[0] if views and isinstance(views[0], BoardView) else None


def _forward_pan_to_view(item, event) -> bool:
    """Alt+clic ou bouton central sur un item : démarre le pan de la vue (comme dans les softs de compositing)."""
    if event.button() == Qt.MouseButton.MiddleButton or (
        event.button() == Qt.MouseButton.LeftButton and event.modifiers() & Qt.KeyboardModifier.AltModifier
    ):
        view = _pan_view(item)
        if view is not None:
            view.start_pan(event.scenePos())
            event.accept()
            return True
    return False


def _pan_move_if_active(item, event) -> bool:
    """Si un pan est en cours (démarré sur cet item qui a le grab souris), applique le déplacement. Sinon False."""
    view = _pan_view(item)
    if view is not None and getattr(view, "_panning", False):
        view.pan_to(event.scenePos())
        event.accept()
        return True
    return False


def _pan_stop_if_active(item, event) -> bool:
    """Si un pan est en cours, le termine. Sinon False."""
    view = _pan_view(item)
    if view is not None and getattr(view, "_panning", False):
        view.stop_pan()
        event.accept()
        return True
    return False


class BoardItem(QGraphicsPixmapItem):
    """Image du board : déplaçable/sélectionnable, redimensionnable par les BOUTONS Taille ± de la barre,
    persistée via `on_geom`."""

    def __init__(self, entry: dict, pixmap: QPixmap, on_geom=None, on_released=None, on_hover=None, on_shake=None, on_press=None):
        """Crée l'item à partir d'une entrée {id, file, x, y, scale} et de son pixmap."""
        super().__init__(pixmap)
        self.entry_id = entry["id"]
        self._on_geom = on_geom
        self._on_released = on_released
        self._on_hover = on_hover
        self._on_shake = on_shake
        self._on_press = on_press
        self._move_hist = []
        self._ejected = False  # True après un secouement : l'image ne rentre plus dans un cadre pendant ce drag
        self.setFlags(
            QGraphicsPixmapItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsPixmapItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsPixmapItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setScale(entry.get("scale", 1.0))
        self.setPos(entry.get("x", 0.0), entry.get("y", 0.0))

    def itemChange(self, change, value):
        """Persiste la position au déplacement."""
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and self._on_geom is not None:
            self._on_geom(self.entry_id, value.x(), value.y(), None)
        return super().itemChange(change, value)

    def mousePressEvent(self, event) -> None:
        """Nouveau clic/drag : on réinitialise l'éjection et le bannissement des cadres. Alt+clic / bouton central = pan."""
        self._ejected = False
        if self._on_press is not None:
            self._on_press(self)
        if _forward_pan_to_view(self, event):
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        """Pendant le pan (démarré sur cet item) : applique le pan. Sinon drag : aperçu cadre + secouement."""
        if _pan_move_if_active(self, event):
            return
        super().mouseMoveEvent(event)
        if self._on_hover is not None:
            self._on_hover(self)
        self._track_shake(event.scenePos())

    def _track_shake(self, scene_pos: QPointF) -> None:
        """Détecte un secouement (allers-retours rapides) pendant le drag : éjecte l'image de son cadre."""
        now = time.monotonic()
        self._move_hist.append((now, scene_pos.x(), scene_pos.y()))
        self._move_hist = [m for m in self._move_hist if now - m[0] <= 0.6]
        if len(self._move_hist) < 6 or self._on_shake is None:
            return
        signs = []
        for (_, x0, y0), (_, x1, y1) in zip(self._move_hist, self._move_hist[1:]):
            dx, dy = x1 - x0, y1 - y0
            if abs(dx) >= abs(dy):
                if abs(dx) >= 20:  # sensibilité /5 : amplitude >= 20 px
                    signs.append(1 if dx > 0 else -1)
            elif abs(dy) >= 20:
                signs.append(1 if dy > 0 else -1)
        reversals = sum(1 for a, b in zip(signs, signs[1:]) if a != b)
        if reversals >= 4:
            self._move_hist.clear()
            self._ejected = True  # tant qu'on reste cliqué, l'image ne rentre plus dans un cadre
            self._on_shake(self)

    def mouseReleaseEvent(self, event) -> None:
        """Fin du pan ou du drag (bouton gauche uniquement) : notifie le dialog pour assigner l'image à un cadre."""
        if _pan_stop_if_active(self, event):
            return
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton and self._on_released is not None:
            self._on_released(self)


class BoardFrame(QGraphicsRectItem):
    """Encadrement du board : titre + couleur + bordure unie ou pointillée, déplaçable/redimensionnable, persisté."""

    def __init__(self, entry: dict, on_geom=None, on_group_move=None, on_style=None):
        """Crée le cadre à partir d'une entrée {id, title, color, dashed, x, y, w, h, images}."""
        super().__init__(0, 0, entry.get("w", 320.0), entry.get("h", 200.0))
        self.entry_id = entry["id"]
        self.image_ids = list(entry.get("images", []))
        self._on_geom = on_geom
        self._on_group_move = on_group_move
        self._on_style = on_style
        self.setPos(entry.get("x", 0.0), entry.get("y", 0.0))
        self.setZValue(-1)
        self.setFlags(
            QGraphicsRectItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsRectItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.title_item = QGraphicsTextItem(entry.get("title") or "", self)
        self.title_item.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.title_item.document().contentsChanged.connect(self._persist_title)
        self.apply_style(entry)

    def mousePressEvent(self, event) -> None:
        """Le cadre n'a pas de poignée de resize (il s'adapte à son contenu) : Alt+clic / bouton central = pan."""
        if _forward_pan_to_view(self, event):
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        """Pendant un pan démarré sur le cadre (il a le grab souris) : applique le pan."""
        if _pan_move_if_active(self, event):
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        """Fin du pan éventuel."""
        if _pan_stop_if_active(self, event):
            return
        super().mouseReleaseEvent(event)

    def _persist_title(self) -> None:
        """Persiste le titre quand il est édité au double-clic (édition inline)."""
        if self._on_style is not None:
            self._on_style(self.entry_id, self.title_item.toPlainText())

    def apply_style(self, entry: dict) -> None:
        """Applique la couleur / le pointillé / le titre depuis l'entrée."""
        color = QColor(entry.get("color") or "#e8862e")
        pen = QPen(color, 2)
        if entry.get("dashed"):
            pen.setStyle(Qt.PenStyle.DashLine)
        self.setPen(pen)
        fill = QColor(color)
        fill.setAlpha(40)
        self.setBrush(QBrush(fill))
        title = entry.get("title") or ""
        if self.title_item.toPlainText() != title:
            self.title_item.setPlainText(title)
        self.title_item.setDefaultTextColor(color)
        font = QFont(self.title_item.font())
        font.setPointSize(entry.get("title_size", board_core.DEFAULT_FRAME_TITLE_SIZE))
        self.title_item.setFont(font)
        self._place_title()

    def _place_title(self) -> None:
        """Ancre le titre en haut à gauche, AU-DESSUS du cadre (selon la hauteur réelle du texte)."""
        self.title_item.setPos(4, -self.title_item.boundingRect().height() - 4)

    def itemChange(self, change, value):
        """Persiste la position au déplacement (et déplace les images groupées du même delta) ; poignée selon la sélection.
        Pendant un aperçu live (`_previewing`) rien n'est persisté ni déplacé."""
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and not getattr(self, "_previewing", False):
            delta = value - self.pos()
            if self._on_group_move is not None and (delta.x() or delta.y()):
                self._on_group_move(self.entry_id, delta.x(), delta.y())
            if self._on_geom is not None:
                self._on_geom(self.entry_id, value.x(), value.y(), self.rect().width(), self.rect().height())
        return super().itemChange(change, value)


class BoardTextItem(QGraphicsTextItem):
    """Bloc de texte du board : éditable au double-clic, déplaçable, persisté (position + contenu)."""

    def __init__(self, entry: dict, on_geom=None, on_content=None):
        """Crée le bloc à partir d'une entrée {id, text, x, y, color, size}."""
        super().__init__(entry.get("text", ""))
        self.entry_id = entry["id"]
        self._on_geom = on_geom
        self._on_content = on_content
        self.setFlags(
            QGraphicsTextItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsTextItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsTextItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        # pas d'édition au simple clic : le texte est déplaçable ; double-clic pour passer en édition
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.setDefaultTextColor(QColor(entry.get("color") or board_core.DEFAULT_TEXT_COLOR))
        font = QFont(self.font())
        font.setPointSize(entry.get("size", board_core.DEFAULT_TEXT_SIZE))
        self.setFont(font)
        self.setPos(entry.get("x", 0.0), entry.get("y", 0.0))
        self.document().contentsChanged.connect(self._persist_content)

    def mousePressEvent(self, event) -> None:
        """Alt+clic / bouton central sur le texte = pan de la vue."""
        if _forward_pan_to_view(self, event):
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        """Pendant un pan démarré sur le texte : applique le pan."""
        if _pan_move_if_active(self, event):
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        """Fin du pan éventuel."""
        if _pan_stop_if_active(self, event):
            return
        super().mouseReleaseEvent(event)

    def _persist_content(self) -> None:
        """Persiste le texte à chaque modification (édition au clavier)."""
        if self._on_content is not None:
            self._on_content(self.entry_id, self.toPlainText())

    def mouseDoubleClickEvent(self, event) -> None:
        """Double-clic sur le texte : passe en mode édition (TextEditorInteraction) et prend le focus."""
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextEditorInteraction)
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        event.accept()

    def focusOutEvent(self, event) -> None:
        """Quitte le mode édition quand le focus part (simple clic ailleurs = retour au déplacement)."""
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        super().focusOutEvent(event)

    def itemChange(self, change, value):
        """Persiste la position au déplacement."""
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionChange and self._on_geom is not None:
            self._on_geom(self.entry_id, value.x(), value.y())
        return super().itemChange(change, value)


class BoardView(QGraphicsView):
    """Vue du canvas : drag&drop de fichiers image, zoom à la molette, sélection multiple par zone
    (rubber band), pan au Alt+clic, fond uni ou quadrillé, double-clic sur le vide = nouveau bloc de texte."""

    filesDropped = Signal(list, QPointF)  # chemins + position scène du lâcher
    textAtRequested = Signal(QPointF)

    def __init__(self, scene: QGraphicsScene, parent=None):
        """Configure la vue : drops acceptés, rendu lissé, rubber band, scène large pour déplacer librement."""
        super().__init__(scene, parent)
        self.setAcceptDrops(True)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self._grid = False
        self._panning = False
        self._pan_last = None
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
        """Dépose : émet filesDropped avec les chemins locaux d'images ET la position du curseur (scène)."""
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        paths = [p for p in paths if Path(p).suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg"}]
        if paths:
            self.filesDropped.emit(paths, self.mapToScene(event.position().toPoint()))
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

    def wheelEvent(self, event) -> None:
        """Molette = zoom de la vue (avant/arrière selon le sens)."""
        factor = ZOOM_FACTOR if event.angleDelta().y() > 0 else 1 / ZOOM_FACTOR
        self.scale(factor, factor)

    def start_pan(self, scene_pos: QPointF) -> None:
        """Démarre un pan (Alt+clic ou bouton central de la souris) depuis une position scène."""
        self._panning = True
        self._pan_last = self.mapFromScene(scene_pos)
        self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)

    def mousePressEvent(self, event) -> None:
        """Alt + clic gauche OU bouton central = début du pan (déplacement dans le canvas, façon compositing)."""
        if event.button() == Qt.MouseButton.MiddleButton or (
            event.button() == Qt.MouseButton.LeftButton and event.modifiers() & Qt.KeyboardModifier.AltModifier
        ):
            self.start_pan(self.mapToScene(event.position().toPoint()))
            event.accept()
            return
        super().mousePressEvent(event)

    def pan_to(self, scene_pos: QPointF) -> None:
        """Applique un déplacement de pan depuis une position scène (utilisé aussi quand un item a le grab souris)."""
        pos = self.mapFromScene(scene_pos)
        delta = pos - self._pan_last
        self._pan_last = pos
        self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
        self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())

    def stop_pan(self) -> None:
        """Termine le pan : restaure le curseur."""
        self._panning = False
        self.viewport().unsetCursor()

    def mouseMoveEvent(self, event) -> None:
        """Pendant le pan (Alt ou bouton central enfoncé) : déplace les barres de défilement."""
        if getattr(self, "_panning", False):
            self.pan_to(self.mapToScene(event.position().toPoint()))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        """Fin du pan : restaure le curseur."""
        if getattr(self, "_panning", False):
            self.stop_pan()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        """Double-clic sur le canvas vide : demande la création d'un bloc de texte à la position du clic."""
        if event.button() == Qt.MouseButton.LeftButton and self.itemAt(event.position().toPoint()) is None:
            self.textAtRequested.emit(self.mapToScene(event.position().toPoint()))
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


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
        self.btn_add.setIcon(image_icon(22))
        self.btn_add.setToolTip(tr("board_add_image"))
        self.btn_add.clicked.connect(self._ask_add_images)
        toolbar.addWidget(self.btn_add)
        self.btn_frame = QToolButton()
        self.btn_frame.setIcon(frame_icon(22))
        self.btn_frame.setToolTip(tr("board_add_frame") + " (G)")
        self.btn_frame.clicked.connect(lambda: self.add_frame())
        toolbar.addWidget(self.btn_frame)
        self.btn_text = QToolButton()
        self.btn_text.setIcon(text_icon(22))
        self.btn_text.setToolTip(tr("board_add_text"))
        self.btn_text.clicked.connect(lambda: self.add_text())
        toolbar.addWidget(self.btn_text)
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
        self.btn_scale_down = QToolButton()
        self.btn_scale_down.setText("\u2212")
        self.btn_scale_down.setToolTip(tr("board_scale_down"))
        self.btn_scale_down.clicked.connect(lambda: self._scale_selected(1 / SCALE_FACTOR))
        toolbar.addWidget(self.btn_scale_down)
        self.btn_scale_up = QToolButton()
        self.btn_scale_up.setText("+")
        self.btn_scale_up.setToolTip(tr("board_scale_up"))
        self.btn_scale_up.clicked.connect(lambda: self._scale_selected(SCALE_FACTOR))
        toolbar.addWidget(self.btn_scale_up)
        toolbar.addSpacing(8)
        toolbar.addSpacing(8)
        # section contextuelle : visible quand un CADRE est sélectionné (color picker + style de bordure)
        self.frame_controls = QWidget()
        fc = QHBoxLayout(self.frame_controls)
        fc.setContentsMargins(0, 0, 0, 0)
        self.frame_color_btn = QToolButton()
        self.frame_color_btn.setAutoRaise(True)
        self.frame_color_btn.setToolTip(tr("board_frame_color"))
        self.frame_color_btn.clicked.connect(self._pick_frame_color)
        fc.addWidget(self.frame_color_btn)
        self.frame_style_combo = QComboBox()
        self.frame_style_combo.addItem(line_solid_icon(20), tr("board_line_solid"), False)
        self.frame_style_combo.addItem(line_dashed_icon(20), tr("board_line_dashed"), True)
        self.frame_style_combo.currentIndexChanged.connect(self._on_style_combo)
        fc.addWidget(self.frame_style_combo)
        self.frame_title_size = QSpinBox()
        self.frame_title_size.setRange(8, 72)
        self.frame_title_size.setValue(board_core.DEFAULT_FRAME_TITLE_SIZE)
        self.frame_title_size.setToolTip(tr("board_title_size"))
        self.frame_title_size.valueChanged.connect(self._on_title_size)
        fc.addWidget(self.frame_title_size)
        self.frame_controls.hide()
        toolbar.addWidget(self.frame_controls)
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
        self.view.textAtRequested.connect(self.add_text_at)
        self._hover_frame = None
        self._hover_saved = None
        self._banished = set()  # cadres interdits de réassignation jusqu'au prochain clic
        QShortcut(QKeySequence.Save, self, self._save)
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self._on_canvas_context_menu)
        layout.addWidget(self.view)
        # petit bouton "recentrer" en bas à droite du canvas
        self.btn_recenter = QToolButton(self)
        self.btn_recenter.setText("\u25ce")
        self.btn_recenter.setToolTip(tr("board_recenter"))
        self.btn_recenter.setFixedSize(30, 30)
        self.btn_recenter.clicked.connect(self._recenter)
        self.btn_recenter.show()
        self._place_recenter_btn()
        self.reload()

    def resizeEvent(self, event) -> None:
        """Garde le bouton recentrer ancré en bas à droite du canvas."""
        super().resizeEvent(event)
        self._place_recenter_btn()

    def _place_recenter_btn(self) -> None:
        """Positionne le bouton recentrer en bas à droite du canvas, DÉCALÉ du coin pour ne pas
        recouvrir les sliders de défilement (marge de 26 px)."""
        self.btn_recenter.move(self.view.x() + self.view.width() - 38 - 26, self.view.y() + self.view.height() - 38 - 26)

    def _recenter(self) -> None:
        """Recentre la vue : zoom à 1 et centré sur le contenu du canvas (ou l'origine si vide)."""
        self.view.resetTransform()
        items_rect = self.scene.itemsBoundingRect()
        center = items_rect.center() if not items_rect.isNull() else QPointF(0, 0)
        self.view.centerOn(center)

    def reload(self) -> None:
        """Recrée tous les items du canvas (encadrements puis images) depuis le projet."""
        self.scene.clear()
        self._hover_frame = None
        self._hover_saved = None
        for entry in self.project.list_board_frames():
            self.scene.addItem(BoardFrame(entry, on_geom=self._on_frame_geom, on_group_move=self._move_group, on_style=self._on_frame_style))
        for entry in self.project.list_board_images():
            pixmap = QPixmap(str(self.project.effective_root() / "board" / entry["file"]))
            if pixmap.isNull():
                continue
            item = BoardItem(entry, pixmap, on_geom=self._on_item_geom, on_released=self._assign_item_to_frame, on_hover=self._on_item_hover, on_shake=self._on_item_shake, on_press=self._on_item_press)
            item.setZValue(entry.get("z", 0))
            self.scene.addItem(item)
        for entry in self.project.list_board_texts():
            self.scene.addItem(BoardTextItem(entry, on_geom=self._on_text_geom, on_content=self._on_text_content))
        QShortcut(QKeySequence("G"), self, self.group_selected)
        self.scene.selectionChanged.connect(self._update_selection_toolbar)

    def add_frame(self, title: str = "", color: str = "#e8862e", dashed: bool = False) -> dict:
        """Ajoute un encadrement au board (titre/couleur/pointillé), l'affiche au centre de la vue, persiste. Retourne l'entrée."""
        center = self.view.mapToScene(self.view.viewport().rect().center())
        entry = self.project.add_board_frame(title=title or tr("board_frame_default"), color=color, dashed=dashed)
        self.project.set_board_frame_geom(entry["id"], x=center.x() - 160, y=center.y() - 100)
        frame = BoardFrame(self.project.list_board_frames()[-1], on_geom=self._on_frame_geom, on_group_move=self._move_group, on_style=self._on_frame_style)
        self.scene.addItem(frame)
        self.changed.emit()
        return entry

    def add_text(self, text: str = "") -> dict:
        """Ajoute un bloc de texte au centre de la vue (éditable au double-clic), persisté. Retourne l'entrée."""
        center = self.view.mapToScene(self.view.viewport().rect().center())
        return self.add_text_at(center, text=text)

    def add_text_at(self, pos: QPointF, text: str = "") -> dict:
        """Ajoute un bloc de texte à la position `pos` (double-clic sur le canvas), sélectionné et en édition. Retourne l'entrée."""
        entry = self.project.add_board_text(text=text, x=pos.x(), y=pos.y())
        item = BoardTextItem(entry, on_geom=self._on_text_geom, on_content=self._on_text_content)
        self.scene.addItem(item)
        item.setSelected(True)
        item.setFocus(Qt.FocusReason.MouseFocusReason)
        self.changed.emit()
        return entry

    def _on_text_geom(self, text_id: str, x: float, y: float) -> None:
        """Persiste la position d'un bloc de texte déplacé."""
        self.project.set_board_text_geom(text_id, x=x, y=y)
        self.changed.emit()

    def _on_text_content(self, text_id: str, text: str) -> None:
        """Persiste le contenu d'un bloc de texte édité."""
        self.project.set_board_text_content(text_id, text=text)
        self.changed.emit()

    def group_selected(self) -> dict | None:
        """Raccourci G : crée un encadrement englobant les images sélectionnées et les groupe (déplacer le cadre les déplacera)."""
        items = [i for i in self.scene.selectedItems() if isinstance(i, BoardItem)]
        if not items:
            return None
        rect = items[0].sceneBoundingRect()
        for item in items[1:]:
            rect = rect.united(item.sceneBoundingRect())
        margin = FRAME_MARGIN
        ids = [i.entry_id for i in items]
        entry = self.project.add_board_frame(
            title=tr("board_frame_default"),
            x=rect.left() - margin, y=rect.top() - margin,
            w=rect.width() + 2 * margin, h=rect.height() + 2 * margin,
            image_ids=ids,
        )
        self.scene.addItem(BoardFrame(entry, on_geom=self._on_frame_geom, on_group_move=self._move_group, on_style=self._on_frame_style))
        self.changed.emit()
        return entry

    def _move_group(self, frame_id: str, dx: float, dy: float) -> None:
        """Déplace (du même delta) toutes les images groupées dans le cadre déplacé."""
        entry = board_core.get_frame(self.project.data, frame_id)
        if entry is None:
            return
        for item in self.scene.items():
            if isinstance(item, BoardItem) and item.entry_id in entry.get("images", []):
                item.setPos(item.pos().x() + dx, item.pos().y() + dy)

    def _frame_at(self, item: BoardItem) -> BoardFrame | None:
        """Cadre cible d'une image : d'abord celui qui contient son CENTRE ; sinon, si l'image APPARTIENT
        déjà à un cadre et qu'elle le chevauche encore (intersection), ce cadre — comme ça on peut
        la bouger dans son cadre et il s'adapte à son contenu, la sortie se fait au secouement."""
        rect = item.sceneBoundingRect()
        center = rect.center()
        member = None
        for candidate in self.scene.items():
            if not isinstance(candidate, BoardFrame) or candidate.entry_id in self._banished:
                continue
            if candidate.sceneBoundingRect().contains(center):
                return candidate
            if item.entry_id in candidate.image_ids:
                member = candidate
        if member is not None and member.sceneBoundingRect().intersects(rect):
            return member
        return None

    def _on_item_hover(self, item: BoardItem) -> None:
        """Pendant le drag d'une image : le cadre survolé GRANDIT EN DIRECT pour montrer la taille
        qu'il aura au lâcher (rien n'est persisté). Image secouée = éjectée : on ne la rentre plus."""
        if getattr(item, "_ejected", False):
            self._restore_hover()
            return
        target = self._frame_at(item)
        if target is None:
            self._restore_hover()
            return
        fit = self._compute_fit(target, extra=(item,))
        if fit is None:
            self._restore_hover()
            return
        if self._hover_frame is not target:
            self._restore_hover()
            self._hover_frame = target
            self._hover_saved = (target.pos(), target.rect().width(), target.rect().height())
        new_pos, w, h = fit
        target._previewing = True
        target.setPos(new_pos)
        target.setRect(0, 0, w, h)
        target._place_title()
        target._previewing = False

    def _restore_hover(self) -> None:
        """Restaure la géométrie d'origine du cadre qui était en aperçu live (sans persister)."""
        if self._hover_frame is not None and self._hover_saved is not None:
            pos, w, h = self._hover_saved
            frame = self._hover_frame
            frame._previewing = True
            frame.setPos(pos)
            frame.setRect(0, 0, w, h)
            frame._place_title()
            frame._previewing = False
        self._hover_frame = None
        self._hover_saved = None

    def _save(self) -> None:
        """Ctrl+S dans le canvas : sauvegarde le projet (cocon)."""
        self.project.force_save()

    def _on_item_press(self, item: BoardItem) -> None:
        """Nouveau clic sur une image : lève le bannissement des cadres (on peut se réassigner)."""
        self._banished.clear()

    def _ungroup_item(self, item: BoardItem) -> None:
        """Dégrouper : sort l'image de tous ses cadres (réajustés au contenu) et BANNIT ces cadres :
        l'image ne s'y réassignera pas tant qu'on n'a pas lâché et recliqué dessus."""
        changed = False
        for frame in [f for f in self.scene.items() if isinstance(f, BoardFrame)]:
            if item.entry_id in frame.image_ids:
                frame.image_ids.remove(item.entry_id)
                self.project.set_board_frame_images(frame.entry_id, frame.image_ids)
                self._banished.add(frame.entry_id)
                self._fit_frame_to_content(frame)
                changed = True
        if changed:
            self.changed.emit()

    def _on_item_shake(self, item: BoardItem) -> None:
        """Secouer une image qui est dans un cadre l'en éjecte (dégrouper + bannissement)."""
        self._ungroup_item(item)

    def _assign_item_to_frame(self, item: BoardItem) -> None:
        """Au lâcher d'une image : l'assigne au cadre qu'elle intersecte (ou la retire de tous les cadres),
        applique la taille aperçue (ou restaure le cadre si l'image est sortie)."""
        target = None if getattr(item, "_ejected", False) else self._frame_at(item)
        changed = False
        for frame in [f for f in self.scene.items() if isinstance(f, BoardFrame)]:
            if item.entry_id in frame.image_ids and frame is not target:
                frame.image_ids.remove(item.entry_id)
                self.project.set_board_frame_images(frame.entry_id, frame.image_ids)
                self._fit_frame_to_content(frame)
                changed = True
        if target is not None:
            if item.entry_id not in target.image_ids:
                target.image_ids.append(item.entry_id)
                self.project.set_board_frame_images(target.entry_id, target.image_ids)
                changed = True
            if self._hover_frame is target and self._hover_saved is not None:
                # aperçu live actif : on applique exactement la géométrie aperçue (sans rajouter de marge)
                self.project.set_board_frame_geom(target.entry_id, x=target.pos().x(), y=target.pos().y(), w=target.rect().width(), h=target.rect().height())
            else:
                self._fit_frame_to_content(target)
        else:
            self._restore_hover()
        self._hover_frame = None
        self._hover_saved = None
        if changed:
            self.changed.emit()

    def _compute_fit(self, frame: BoardFrame, extra=()) -> tuple | None:
        """Calcule (sans appliquer) la géométrie que prendrait le cadre pour englober UNIQUEMENT
        ses images (+ `extra`), marge incluse : la taille ne dépend que du contenu, elle ne s'accumule
        jamais. Retourne (position, largeur, hauteur), ou None s'il n'y a aucune image."""
        rect = None
        ids = set(frame.image_ids)
        for item in self.scene.items():
            if isinstance(item, BoardItem) and (item.entry_id in ids or item in extra):
                r = item.sceneBoundingRect()
                rect = r if rect is None else rect.united(r)
        if rect is None:
            return None
        margin = FRAME_MARGIN
        local = frame.mapRectFromScene(QRectF(rect.left() - margin, rect.top() - margin, rect.width() + 2 * margin, rect.height() + 2 * margin))
        return (frame.pos() + local.topLeft(), local.width(), local.height())

    def _fit_frame_to_content(self, frame: BoardFrame) -> None:
        """Agrandit le cadre pour englober toutes ses images (marge incluse) ; le rect reste ancré en (0,0)
        et le titre reste ancré en haut à gauche au-dessus du cadre. Persiste la géométrie."""
        fit = self._compute_fit(frame)
        if fit is None:
            return
        new_pos, w, h = fit
        frame.setPos(new_pos)
        frame.setRect(0, 0, w, h)
        frame._place_title()
        self.project.set_board_frame_geom(frame.entry_id, x=new_pos.x(), y=new_pos.y(), w=w, h=h)

    def _update_selection_toolbar(self) -> None:
        """Affiche la section « cadre » (couleur + style de bordure) quand un cadre est sélectionné, sinon la masque."""
        item = self._selected_item()
        is_frame = isinstance(item, BoardFrame)
        self.frame_controls.setVisible(is_frame)
        if not is_frame:
            return
        entry = board_core.get_frame(self.project.data, item.entry_id) or {}
        self.frame_color_btn.setIcon(color_icon(entry.get("color") or "#e8862e", 18))
        self.frame_style_combo.blockSignals(True)
        self.frame_style_combo.setCurrentIndex(1 if entry.get("dashed") else 0)
        self.frame_style_combo.blockSignals(False)
        self.frame_title_size.blockSignals(True)
        self.frame_title_size.setValue(entry.get("title_size", board_core.DEFAULT_FRAME_TITLE_SIZE))
        self.frame_title_size.blockSignals(False)

    def _pick_frame_color(self) -> None:
        """Color picker du cadre sélectionné (QColorDialog) puis persistance."""
        item = self._selected_item()
        if not isinstance(item, BoardFrame):
            return
        entry = board_core.get_frame(self.project.data, item.entry_id) or {}
        color = QColorDialog.getColor(QColor(entry.get("color") or "#e8862e"), self, tr("board_frame_color"))
        if color.isValid():
            self.set_frame_color(item.entry_id, color.name())

    def _on_style_combo(self, index: int) -> None:
        """Combo style de bordure (icône pleine/pointillée) : applique au cadre sélectionné."""
        item = self._selected_item()
        if isinstance(item, BoardFrame):
            self.set_frame_dashed(item.entry_id, bool(self.frame_style_combo.itemData(index)))

    def _on_frame_style(self, frame_id: str, title: str) -> None:
        """Persiste le titre du cadre édité au double-clic."""
        self.project.set_board_frame_style(frame_id, title=title)
        self.changed.emit()

    def _on_title_size(self, size: int) -> None:
        """Change la taille de police du titre du cadre sélectionné (persistée + réappliquée)."""
        item = self._selected_item()
        if isinstance(item, BoardFrame):
            self.project.set_board_frame_style(item.entry_id, title_size=size)
            item.apply_style(board_core.get_frame(self.project.data, item.entry_id) or {})
            self.changed.emit()

    def rename_frame(self, frame_id: str, title: str) -> None:
        """Renomme un encadrement (persisté) et met à jour son titre affiché."""
        self.project.set_board_frame_style(frame_id, title=title)
        self._restyle_frame(frame_id)
        self.changed.emit()

    def set_frame_color(self, frame_id: str, color: str) -> None:
        """Change la couleur d'un encadrement (persistée) et réapplique le style."""
        self.project.set_board_frame_style(frame_id, color=color)
        self._restyle_frame(frame_id)
        self.changed.emit()

    def set_frame_dashed(self, frame_id: str, dashed: bool) -> None:
        """Passe la bordure d'un encadrement en pointillé/uni (persisté)."""
        self.project.set_board_frame_style(frame_id, dashed=dashed)
        self._restyle_frame(frame_id)
        self.changed.emit()

    def delete_frame(self, frame_id: str) -> None:
        """Supprime un encadrement du board et du canvas."""
        self.project.remove_board_frame(frame_id)
        for item in list(self.scene.items()):
            if isinstance(item, BoardFrame) and item.entry_id == frame_id:
                self.scene.removeItem(item)
        self.changed.emit()

    def _restyle_frame(self, frame_id: str) -> None:
        """Réapplique le style (titre/couleur/pointillé) de l'item cadre correspondant à l'entrée à jour."""
        entry = board_core.get_frame(self.project.data, frame_id)
        for item in self.scene.items():
            if isinstance(item, BoardFrame) and item.entry_id == frame_id and entry is not None:
                item.apply_style(entry)

    def _on_item_geom(self, image_id: str, x: float | None, y: float | None, scale: float | None) -> None:
        """Persiste la géométrie d'une image déplacée/redimensionnée."""
        self.project.set_board_image_geom(image_id, x=x, y=y, scale=scale)
        self.changed.emit()

    def _on_frame_geom(self, frame_id: str, x: float, y: float, w: float, h: float) -> None:
        """Persiste la géométrie d'un encadrement déplacé/redimensionné."""
        self.project.set_board_frame_geom(frame_id, x=x, y=y, w=w, h=h)
        self.changed.emit()

    def add_image_files(self, paths: list, pos: QPointF | None = None) -> list:
        """Ajoute des images (chemins) au board : copie dans `board/`, item au canvas, persistance.
        Si `pos` est donné (drop souris), la 1re image est centrée sous le curseur ; sinon cascade en haut à gauche.
        Retourne les entrées."""
        entries = []
        for path in paths:
            entry = self.project.add_board_image(path)
            pixmap = QPixmap(str(self.project.effective_root() / "board" / entry["file"]))
            if not pixmap.isNull():
                item = BoardItem(entry, pixmap, on_geom=self._on_item_geom, on_released=self._assign_item_to_frame, on_hover=self._on_item_hover, on_shake=self._on_item_shake, on_press=self._on_item_press)
                if pos is not None:
                    item.setPos(pos.x() - pixmap.width() * item.scale() / 2 + 24 * len(entries),
                                pos.y() - pixmap.height() * item.scale() / 2 + 24 * len(entries))
                else:
                    item.setPos(40 + 24 * len(entries), 40 + 24 * len(entries))
                item.setZValue(entry.get("z", 0))
                self.scene.addItem(item)
            entries.append(entry)
        if entries:
            self._sync_geom_all()
            self.changed.emit()
        return entries

    def _ask_add_images(self) -> None:
        """Sélecteur multi-fichiers d'images puis ajout au board."""
        paths, _ = QFileDialog.getOpenFileNames(self, tr("board_add_image"), "", IMAGE_FILTER, options=QFileDialog.Option.DontUseNativeDialog)
        if paths:
            self.add_image_files(paths)


    def _sync_geom_all(self) -> None:
        """Persiste la géométrie (position/échelle) de tous les items du canvas."""
        for item in self.scene.items():
            if isinstance(item, BoardItem):
                self.project.set_board_image_geom(item.entry_id, x=item.pos().x(), y=item.pos().y(), scale=item.scale())

    def _selected_item(self):
        """Retourne l'item du board (image, cadre ou texte) actuellement sélectionné, sinon None."""
        for item in self.scene.selectedItems():
            if isinstance(item, (BoardItem, BoardFrame, BoardTextItem)):
                return item
        return None

    def _scale_selected(self, factor: float) -> None:
        """Redimensionne l'IMAGE sélectionnée (échelle × factor, boutons Taille ±) et persiste."""
        item = self._selected_item()
        if not isinstance(item, BoardItem):
            return
        item.setScale(item.scale() * factor)
        self.project.set_board_image_geom(item.entry_id, scale=item.scale())
        self.changed.emit()

    def _set_z_order(self, item: BoardItem, mode: str) -> None:
        """Change l'ordre z d'une image (front/back/forward/backward) : réassigne les z des images,
        applique les zValue et persiste."""
        items = sorted((i for i in self.scene.items() if isinstance(i, BoardItem)), key=lambda i: i.zValue())
        if item not in items:
            return
        idx = items.index(item)
        if mode == "front":
            items.append(items.pop(idx))
        elif mode == "back":
            items.insert(0, items.pop(idx))
        elif mode == "forward" and idx < len(items) - 1:
            items[idx], items[idx + 1] = items[idx + 1], items[idx]
        elif mode == "backward" and idx > 0:
            items[idx], items[idx - 1] = items[idx - 1], items[idx]
        else:
            return
        for z, it in enumerate(items):
            it.setZValue(z)
            self.project.set_board_image_geom(it.entry_id, z=z)
        self.changed.emit()

    def _delete_selected(self) -> None:
        """Supprime l'item sélectionné (image : fichier copié inclus ; ou encadrement) et du canvas."""
        item = self._selected_item()
        if item is None:
            return
        if isinstance(item, BoardFrame):
            self.delete_frame(item.entry_id)
        elif isinstance(item, BoardTextItem):
            self.project.remove_board_text(item.entry_id)
            self.scene.removeItem(item)
            self.changed.emit()
        else:
            self.project.remove_board_image(item.entry_id)
            self.scene.removeItem(item)
            self.changed.emit()

    def _on_bg_changed(self, index: int) -> None:
        """Fond uni ou quadrillé selon le combo."""
        self.view.set_grid(self.bg_combo.itemData(index) == "grid")

    def _on_canvas_context_menu(self, pos) -> None:
        """Clic droit sur le canvas : image → « Supprimer l'image » ; encadrement → renommer / couleur / pointillé / supprimer."""
        item = self.view.itemAt(pos)
        while item is not None and not isinstance(item, (BoardItem, BoardFrame, BoardTextItem)):
            item = item.parentItem()
        if isinstance(item, BoardTextItem):
            menu = QMenu(self)
            action_delete = menu.addAction(tr("board_delete_text"))
            if menu.exec(self.view.viewport().mapToGlobal(pos)) == action_delete:
                self.project.remove_board_text(item.entry_id)
                self.scene.removeItem(item)
                self.changed.emit()
            return
        if item is None:
            return
        menu = QMenu(self)
        if isinstance(item, BoardFrame):
            entry = board_core.get_frame(self.project.data, item.entry_id) or {}
            action_rename = menu.addAction(tr("board_frame_rename"))
            action_color = menu.addAction(tr("board_frame_color"))
            action_dashed = menu.addAction(tr("board_frame_dashed"))
            action_dashed.setCheckable(True)
            action_dashed.setChecked(bool(entry.get("dashed")))
            menu.addSeparator()
            action_delete = menu.addAction(tr("board_frame_delete"))
            chosen = menu.exec(self.view.viewport().mapToGlobal(pos))
            if chosen == action_rename:
                title, ok = QInputDialog.getText(self, tr("board_frame_rename"), tr("board_frame_name"), text=entry.get("title", ""))
                if ok and title.strip():
                    self.rename_frame(item.entry_id, title.strip())
            elif chosen == action_color:
                color = QColorDialog.getColor(QColor(entry.get("color") or "#e8862e"), self, tr("board_frame_color"))
                if color.isValid():
                    self.set_frame_color(item.entry_id, color.name())
            elif chosen == action_dashed:
                self.set_frame_dashed(item.entry_id, action_dashed.isChecked())
            elif chosen == action_delete:
                self.delete_frame(item.entry_id)
            return
        if not isinstance(item, BoardItem):
            return
        menu = QMenu(self)
        action_ungroup = menu.addAction(tr("board_ungroup"))
        menu.addSeparator()
        action_front = menu.addAction(tr("board_z_front"))
        action_forward = menu.addAction(tr("board_z_forward"))
        action_backward = menu.addAction(tr("board_z_backward"))
        action_back = menu.addAction(tr("board_z_back"))
        menu.addSeparator()
        action_delete = menu.addAction(tr("board_delete"))
        chosen = menu.exec(self.view.viewport().mapToGlobal(pos))
        if chosen == action_delete:
            self.project.remove_board_image(item.entry_id)
            self.scene.removeItem(item)
            self.changed.emit()
        elif chosen == action_ungroup:
            self._ungroup_item(item)
        elif chosen == action_front:
            self._set_z_order(item, "front")
        elif chosen == action_forward:
            self._set_z_order(item, "forward")
        elif chosen == action_backward:
            self._set_z_order(item, "backward")
        elif chosen == action_back:
            self._set_z_order(item, "back")

    def keyPressEvent(self, event) -> None:
        """Suppr supprime l'image sélectionnée."""
        if event.key() == Qt.Key.Key_Delete:
            self._delete_selected()
            return
        super().keyPressEvent(event)
