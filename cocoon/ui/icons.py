"""Icônes de l'application : logo embarqué (resources/logos) + château de secours dessiné en QPainter."""

from pathlib import Path

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QPolygon

RESOURCES_DIR = Path(__file__).resolve().parent.parent / "resources"
LOGO_PATH = RESOURCES_DIR / "logos" / "logo.png"
LANDSCAPE_PATH = RESOURCES_DIR / "images" / "home_landscape.jpg"
LEGACY_LOGO_PATH = RESOURCES_DIR / "logo.png"

BLUE = QColor("#3a6ea5")
BLUE_DARK = QColor("#2a4f7a")
ORANGE = QColor("#e8862e")


def castle_icon(size: int = 32) -> QIcon:
    """Dessine le château de secours en QPainter (utilisé si aucun fichier logo n'est trouvé)."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    s = size
    painter.setBrush(BLUE)
    painter.drawRect(int(s * 0.10), int(s * 0.46), int(s * 0.52), int(s * 0.46))
    for i in range(3):
        painter.drawRect(int(s * 0.10) + i * int(s * 0.18), int(s * 0.36), int(s * 0.11), int(s * 0.12))
    painter.setBrush(ORANGE)
    painter.drawPolygon(
        QPolygon([
            QPoint(int(s * 0.06), int(s * 0.46)),
            QPoint(int(s * 0.66), int(s * 0.46)),
            QPoint(int(s * 0.36), int(s * 0.20)),
        ])
    )
    painter.save()
    painter.translate(int(s * 0.80), int(s * 0.34))
    painter.rotate(10)
    painter.setBrush(BLUE)
    painter.drawRect(int(-s * 0.085), 0, int(s * 0.17), int(s * 0.58))
    painter.setBrush(ORANGE)
    painter.drawPolygon(
        QPolygon([
            QPoint(int(-s * 0.125), 0),
            QPoint(int(s * 0.125), 0),
            QPoint(0, int(-s * 0.24)),
        ])
    )
    painter.restore()
    painter.setBrush(BLUE_DARK)
    painter.drawRoundedRect(int(s * 0.30), int(s * 0.70), int(s * 0.13), int(s * 0.22), 3, 3)
    painter.end()
    return QIcon(pixmap)


def logo_icon(size: int = 32) -> QIcon:
    """Retourne l'icône du logo (fichier embarqué dans resources/logos), repli sur l'ancien chemin puis sur le château dessiné."""
    for path in (LOGO_PATH, LEGACY_LOGO_PATH):
        if path.exists():
            pixmap = QPixmap(str(path))
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    QSize(size, size),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                return QIcon(scaled)
    return castle_icon(size)
