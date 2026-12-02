"""Graphiques des statistiques par sticker : camembert (pour les compteurs) et barres horizontales (pour les indices). Pur QPainter, aucune dépendance externe (PyInstaller-friendly)."""

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPalette
from PySide6.QtWidgets import QWidget

ChartItem = tuple  # (label: str, valeur: float, couleur_hex: str, texte_affiché: str)


class PieChartWidget(QWidget):
    """Camembert : une part par item, légende à droite (label + texte affiché)."""

    def __init__(self, parent: QWidget | None = None):
        """Crée le widget de camembert vide."""
        super().__init__(parent)
        self._items: list = []
        self.setMinimumSize(340, 200)

    def set_data(self, items: list) -> None:
        """Définit les parts : liste de (label, valeur, couleur hex, texte affiché) ; les valeurs <= 0 sont ignorées."""
        self._items = [it for it in items if it[1] > 0]
        self.update()

    def paintEvent(self, event) -> None:
        """Dessine le camembert (parts proportionnelles) et la légende colorée à droite."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        total = sum(it[1] for it in self._items)
        side = min(200, self.height() - 20)
        rect = QRect(10, 10, side, side)
        text_color = self.palette().color(QPalette.ColorRole.Text)
        start = 0
        for label, value, color, text in self._items:
            span = int(360 * 16 * (value / total)) if total else 0
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawPie(rect, start, span)
            start += span
        x = rect.right() + 16
        y = 16
        for label, value, color, text in self._items:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawRect(x, y, 12, 12)
            painter.setPen(text_color)
            painter.drawText(x + 18, y + 11, f"{label} — {text}")
            y += 18
        painter.end()


class BarChartWidget(QWidget):
    """Barres horizontales normalisées sur la valeur max : pour les indices (lisibilité, TTR, proportion de dialogues…)."""

    def __init__(self, parent: QWidget | None = None):
        """Crée le widget de barres vide."""
        super().__init__(parent)
        self._items: list = []
        self.setMinimumSize(340, 200)

    def set_data(self, items: list) -> None:
        """Définit les barres : liste de (label, valeur, couleur hex, texte affiché) ; longueur = valeur / max."""
        self._items = list(items)
        self.update()

    def paintEvent(self, event) -> None:
        """Dessine une barre horizontale par item, proportionnelle à la valeur maximale."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        text_color = self.palette().color(QPalette.ColorRole.Text)
        max_value = max((it[1] for it in self._items), default=0) or 1
        label_w = 140
        bar_area = self.width() - label_w - 90
        y = 14
        row_h = max(22, (self.height() - 20) // max(1, len(self._items)))
        for label, value, color, text in self._items:
            painter.setPen(text_color)
            painter.drawText(8, y + 14, label[:22])
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawRect(label_w, y, int(bar_area * value / max_value), 16)
            painter.setPen(text_color)
            painter.drawText(label_w + int(bar_area * value / max_value) + 6, y + 13, text)
            y += row_h
        painter.end()
