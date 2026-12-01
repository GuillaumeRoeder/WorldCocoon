from pathlib import Path

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QPolygon

LOGO_PATH = Path(__file__).resolve().parent.parent / "resources" / "logo.png"

BLUE = QColor("#3a6ea5")
BLUE_DARK = QColor("#2a4f7a")
ORANGE = QColor("#e8862e")


def castle_icon(size=32):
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


def logo_icon(size=32):
    if LOGO_PATH.exists():
        pixmap = QPixmap(str(LOGO_PATH))
        if not pixmap.isNull():
            scaled = pixmap.scaled(
                QSize(size, size),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            return QIcon(scaled)
    return castle_icon(size)
