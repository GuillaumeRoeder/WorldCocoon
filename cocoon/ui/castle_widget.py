"""Château vectoriel animé, affiché sur la page d'accueil : les drapeaux ondulent au vent (QTimer + sinus). Couleurs prises dans la palette du thème courant, donc le dessin s'adapte aux thèmes (clair/sombre/sépia/océan)."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPalette, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

TICK_MS = 50
"""Intervalle du timer d'animation (ms)."""

WAVE_SPEED = 0.18
"""Avance de la phase du vent par tick."""

WAVE_AMPLITUDE = 6.0
"""Amplitude (px) de l'ondulation des drapeaux."""


class CastleWidget(QWidget):
    """Dessine un château (corps, tours à créneaux, toits coniques, drapeaux) ; un QTimer fait onduler les drapeaux comme au vent."""

    def __init__(self, parent: QWidget | None = None):
        """Crée le widget (phase à 0, timer arrêté tant que le widget est caché)."""
        super().__init__(parent)
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MS)
        self._timer.timeout.connect(self._tick)
        self.setMinimumSize(280, 190)

    def _tick(self) -> None:
        """Fait avancer la phase du vent et repeint (les drapeaux bougent)."""
        self._phase += WAVE_SPEED
        self.update()

    def showEvent(self, event) -> None:
        """Démarre l'animation à l'affichage."""
        super().showEvent(event)
        if not self._timer.isActive():
            self._timer.start()

    def hideEvent(self, event) -> None:
        """Arrête l'animation quand le widget est masqué."""
        super().hideEvent(event)
        self._timer.stop()

    def _flag_polygon(self, pole_top: QPointF, length: float, height: float, phase: float) -> QPolygonF:
        """Retourne la silhouette d'un drapeau flottant : le bord libre est ondulé par un sinus (effet vent), d'autant plus que l'on s'éloigne du mât."""
        points = [QPointF(pole_top.x(), pole_top.y()), QPointF(pole_top.x() + length, pole_top.y() + height * 0.3 + math.sin(phase) * WAVE_AMPLITUDE * 0.4)]
        steps = 6
        for i in range(1, steps + 1):
            t = i / steps
            wave = math.sin(phase + t * 4.2) * WAVE_AMPLITUDE * t
            points.append(QPointF(pole_top.x() + length * (1.0 - t), pole_top.y() + height * t + wave))
        return QPolygonF(points)

    def paintEvent(self, event) -> None:
        """Dessine le château avec les couleurs de la palette du thème (corps = texte, toits/drapeaux = surbrillance) et les drapeaux animés."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        body = QColor(palette.color(QPalette.ColorRole.Text))
        body.setAlpha(210)
        accent = QColor(palette.color(QPalette.ColorRole.Highlight))
        accent.setAlpha(230)
        door = palette.color(QPalette.ColorRole.Window)
        scale = min(self.width() / 240.0, self.height() / 190.0)
        painter.translate(self.width() / 2.0, self.height() - 4.0)
        painter.scale(scale, scale)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(body)
        painter.drawRect(QRectF(-90, -60, 180, 60))
        painter.setBrush(door)
        painter.drawRoundedRect(QRectF(-14, -36, 28, 36), 12, 12)
        for cx, tower_h in ((-60, 112), (0, 132), (60, 112)):
            painter.setBrush(body)
            painter.drawRect(QRectF(cx - 16, -tower_h, 32, tower_h))
            for i in range(3):
                painter.drawRect(QRectF(cx - 16 + i * 12, -tower_h - 8, 8, 8))
            painter.setBrush(accent)
            painter.drawPolygon(QPolygonF([QPointF(cx - 20, -tower_h - 8), QPointF(cx + 20, -tower_h - 8), QPointF(cx, -tower_h - 34)]))
            pole_top = QPointF(cx, -tower_h - 34 - 14)
            painter.setPen(QPen(body, 2))
            painter.drawLine(pole_top, QPointF(cx, -tower_h - 34))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(accent)
            painter.drawPolygon(self._flag_polygon(pole_top, 28, 15, self._phase + cx * 0.05))
        painter.end()
