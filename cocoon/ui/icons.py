"""Icônes de l'application : logo embarqué (resources/logos) + château de secours dessiné en QPainter."""

from pathlib import Path

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygon

RESOURCES_DIR = Path(__file__).resolve().parent.parent / "resources"
LOGO_PATH = RESOURCES_DIR / "logos" / "logo.png"
HOME_DECOR_PATH = RESOURCES_DIR / "images" / "home_decor.png"
HOME_DECOR_RIGHT_PATH = RESOURCES_DIR / "images" / "home_decor_right.jpg"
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


def _base_pixmap(size: int) -> tuple:
    """Pixmap transparent de `size` + QPainter ouvert (à fermer avec painter.end())."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    return pixmap, painter


def image_icon(size: int = 24) -> QIcon:
    """Icône « image » standard dessinée : cadre + soleil + montagnes."""
    pixmap, painter = _base_pixmap(size)
    s = size
    painter.setPen(QPen(QColor("#888888"), max(1, s // 16)))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(int(s * 0.08), int(s * 0.12), int(s * 0.84), int(s * 0.76), s // 8, s // 8)
    painter.setBrush(QColor("#f2c14e"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(int(s * 0.60), int(s * 0.24), int(s * 0.16), int(s * 0.16))
    painter.setBrush(QColor("#5a9e6f"))
    painter.drawPolygon(QPolygon([
        QPoint(int(s * 0.10), int(s * 0.86)),
        QPoint(int(s * 0.38), int(s * 0.42)),
        QPoint(int(s * 0.62), int(s * 0.86)),
    ]))
    painter.setBrush(QColor("#3a6ea5"))
    painter.drawPolygon(QPolygon([
        QPoint(int(s * 0.42), int(s * 0.86)),
        QPoint(int(s * 0.68), int(s * 0.52)),
        QPoint(int(s * 0.90), int(s * 0.86)),
    ]))
    painter.end()
    return QIcon(pixmap)


def frame_icon(size: int = 24) -> QIcon:
    """Icône « cadre » dessinée (créée ici, aucun standard Qt équivalent) : rectangle avec barre de titre."""
    pixmap, painter = _base_pixmap(size)
    s = size
    painter.setPen(QPen(QColor("#e8862e"), max(1, s // 14)))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(int(s * 0.10), int(s * 0.18), int(s * 0.80), int(s * 0.72), s // 10, s // 10)
    painter.setBrush(QColor("#e8862e"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(int(s * 0.10), int(s * 0.18), int(s * 0.80), int(s * 0.18), s // 10, s // 10)
    painter.end()
    return QIcon(pixmap)


def text_icon(size: int = 24) -> QIcon:
    """Icône « texte » standard dessinée : un « T »."""
    pixmap, painter = _base_pixmap(size)
    s = size
    painter.setPen(QPen(QColor("#888888"), max(2, s // 10), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPoint(int(s * 0.22), int(s * 0.24)), QPoint(int(s * 0.78), int(s * 0.24)))
    painter.drawLine(QPoint(int(s * 0.50), int(s * 0.24)), QPoint(int(s * 0.50), int(s * 0.80)))
    painter.end()
    return QIcon(pixmap)


def line_solid_icon(size: int = 24, color: str = "#888888") -> QIcon:
    """Icône « ligne pleine » : un trait horizontal continu."""
    pixmap, painter = _base_pixmap(size)
    painter.setPen(QPen(QColor(color), max(2, size // 8), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPoint(int(size * 0.10), size // 2), QPoint(int(size * 0.90), size // 2))
    painter.end()
    return QIcon(pixmap)


def line_dashed_icon(size: int = 24, color: str = "#888888") -> QIcon:
    """Icône « pointillé » : un trait horizontal en pointillés."""
    pixmap, painter = _base_pixmap(size)
    painter.setPen(QPen(QColor(color), max(2, size // 8), Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPoint(int(size * 0.10), size // 2), QPoint(int(size * 0.90), size // 2))
    painter.end()
    return QIcon(pixmap)


def map_icon(size: int = 24, color: str = "#888888") -> QIcon:
    """Icône « carte » (board) : une carte pliée avec un repère de localisation."""
    pixmap, painter = _base_pixmap(size)
    pen = QPen(QColor(color), max(2, size // 10), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    s = size
    painter.drawPolygon(QPolygon([
        QPoint(int(s * 0.10), int(s * 0.22)), QPoint(int(s * 0.38), int(s * 0.12)),
        QPoint(int(s * 0.62), int(s * 0.22)), QPoint(int(s * 0.90), int(s * 0.12)),
        QPoint(int(s * 0.90), int(s * 0.80)), QPoint(int(s * 0.62), int(s * 0.90)),
        QPoint(int(s * 0.38), int(s * 0.80)), QPoint(int(s * 0.10), int(s * 0.90)),
    ]))
    painter.drawLine(QPoint(int(s * 0.38), int(s * 0.12)), QPoint(int(s * 0.38), int(s * 0.80)))
    painter.drawLine(QPoint(int(s * 0.62), int(s * 0.22)), QPoint(int(s * 0.62), int(s * 0.90)))
    painter.setBrush(QColor(color))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(QPoint(int(s * 0.50), int(s * 0.45)), int(s * 0.09), int(s * 0.09))
    painter.end()
    return QIcon(pixmap)


def head_icon(size: int = 24, color: str = "#888888") -> QIcon:
    """Petit symbole de tête (personnage) : un cercle (tête) sur un demi-cercle (épaules)."""
    pixmap, painter = _base_pixmap(size)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawEllipse(QPoint(int(size * 0.5), int(size * 0.30)), int(size * 0.20), int(size * 0.20))
    painter.drawEllipse(QPoint(int(size * 0.5), int(size * 0.92)), int(size * 0.36), int(size * 0.36))
    painter.end()
    return QIcon(pixmap)
