"""Thèmes d'interface (QPalette + feuille de style QSS embarquée dans resources/styles)."""

from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

THEMES = ["light", "dark", "sepia", "ocean", "forest"]

RESOURCES_DIR = Path(__file__).resolve().parent.parent / "resources"
STYLES_DIR = RESOURCES_DIR / "styles"

_THEME_COLORS = {
    "light": {
        "window": "#f0f0f0",
        "window_text": "#1a1a1a",
        "base": "#ffffff",
        "alternate_base": "#e8e8e8",
        "text": "#1a1a1a",
        "button": "#e4e4e4",
        "button_text": "#1a1a1a",
        "highlight": "#3a6ea5",
        "highlighted_text": "#ffffff",
        "disabled_text": "#9a9a9a",
        "disabled_button_text": "#9a9a9a",
        "tooltip_base": "#ffffff",
        "tooltip_text": "#1a1a1a",
        "link": "#3a6ea5",
    },
    "dark": {
        "window": "#2b2d30",
        "window_text": "#e8e8e8",
        "base": "#1e1f22",
        "alternate_base": "#2a2c30",
        "text": "#e8e8e8",
        "button": "#3c3f41",
        "button_text": "#e8e8e8",
        "highlight": "#e8862e",
        "highlighted_text": "#1a1a1a",
        "disabled_text": "#777777",
        "disabled_button_text": "#777777",
        "tooltip_base": "#2b2d30",
        "tooltip_text": "#e8e8e8",
        "link": "#e8862e",
    },
    "sepia": {
        "window": "#efe6d0",
        "window_text": "#3b2f1e",
        "base": "#faf3e0",
        "alternate_base": "#f0e6cc",
        "text": "#3b2f1e",
        "button": "#e6d9b8",
        "button_text": "#3b2f1e",
        "highlight": "#a05a2c",
        "highlighted_text": "#faf3e0",
        "disabled_text": "#a4936f",
        "disabled_button_text": "#a4936f",
        "tooltip_base": "#faf3e0",
        "tooltip_text": "#3b2f1e",
        "link": "#a05a2c",
    },
    "ocean": {
        "window": "#2b4a66",
        "window_text": "#e4eef7",
        "base": "#35597a",
        "alternate_base": "#3f6787",
        "text": "#e4eef7",
        "button": "#3f6787",
        "button_text": "#e4eef7",
        "highlight": "#6ba3c9",
        "highlighted_text": "#12253a",
        "disabled_text": "#93a9bd",
        "disabled_button_text": "#93a9bd",
        "tooltip_base": "#35597a",
        "tooltip_text": "#e4eef7",
        "link": "#6ba3c9",
    },
    "forest": {
        "window": "#33452f",
        "window_text": "#e6eedd",
        "base": "#3d523a",
        "alternate_base": "#475e43",
        "text": "#e6eedd",
        "button": "#475e43",
        "button_text": "#e6eedd",
        "highlight": "#9ab584",
        "highlighted_text": "#1c2a17",
        "disabled_text": "#96a88e",
        "disabled_button_text": "#96a88e",
        "tooltip_base": "#3d523a",
        "tooltip_text": "#e6eedd",
        "link": "#9ab584",
    },
}


def build_palette(name: str) -> QPalette:
    """Construit la QPalette du thème demandé (retombe sur « light » si inconnu)."""
    colors = _THEME_COLORS.get(name, _THEME_COLORS["light"])
    palette = QPalette()
    for group in (QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive):
        palette.setColor(group, QPalette.ColorRole.Window, QColor(colors["window"]))
        palette.setColor(group, QPalette.ColorRole.WindowText, QColor(colors["window_text"]))
        palette.setColor(group, QPalette.ColorRole.Base, QColor(colors["base"]))
        palette.setColor(group, QPalette.ColorRole.AlternateBase, QColor(colors["alternate_base"]))
        palette.setColor(group, QPalette.ColorRole.Text, QColor(colors["text"]))
        palette.setColor(group, QPalette.ColorRole.Button, QColor(colors["button"]))
        palette.setColor(group, QPalette.ColorRole.ButtonText, QColor(colors["button_text"]))
        palette.setColor(group, QPalette.ColorRole.Highlight, QColor(colors["highlight"]))
        palette.setColor(group, QPalette.ColorRole.HighlightedText, QColor(colors["highlighted_text"]))
        palette.setColor(group, QPalette.ColorRole.ToolTipBase, QColor(colors["tooltip_base"]))
        palette.setColor(group, QPalette.ColorRole.ToolTipText, QColor(colors["tooltip_text"]))
        palette.setColor(group, QPalette.ColorRole.PlaceholderText, QColor(colors["disabled_text"]))
        palette.setColor(group, QPalette.ColorRole.Link, QColor(colors["link"]))
    disabled = QPalette.ColorGroup.Disabled
    palette.setColor(disabled, QPalette.ColorRole.WindowText, QColor(colors["disabled_text"]))
    palette.setColor(disabled, QPalette.ColorRole.Text, QColor(colors["disabled_text"]))
    palette.setColor(disabled, QPalette.ColorRole.ButtonText, QColor(colors["disabled_button_text"]))
    palette.setColor(disabled, QPalette.ColorRole.Base, QColor(colors["base"]))
    palette.setColor(disabled, QPalette.ColorRole.Window, QColor(colors["window"]))
    return palette


def stylesheet_for(name: str) -> str:
    """Lit la feuille de style QSS embarquée du thème (resources/styles/<name>.qss) ; chaîne vide si absente."""
    path = STYLES_DIR / f"{name}.qss"
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def current_theme() -> str:
    """Retourne le nom du thème persisté (QSettings global), « light » par défaut."""
    return str(QSettings("WorldCocoon", "Cocoon").value("ui_theme", "light"))


def apply_theme(name: str) -> str:
    """Applique le thème à l'application (QPalette + QSS) et retourne le nom retenu."""
    if name not in THEMES:
        name = "light"
    app = QApplication.instance()
    if app is not None:
        app.setPalette(build_palette(name))
        app.setStyleSheet(stylesheet_for(name))
    return name


def set_theme(name: str) -> str:
    """Persiste le thème choisi (QSettings global) puis l'applique ; retourne le nom retenu."""
    if name not in THEMES:
        name = "light"
    QSettings("WorldCocoon", "Cocoon").setValue("ui_theme", name)
    apply_theme(name)
    return name
