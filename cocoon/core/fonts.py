"""Polices de base utilisées en manuscrits et romans (presets) + police par défaut d'un projet."""

DEFAULT_FONT = "Times New Roman"

MANUSCRIPT_FONTS = [
    "Times New Roman",
    "EB Garamond",
    "Garamond",
    "Georgia",
    "Cambria",
    "Palatino Linotype",
    "Book Antiqua",
    "Courier New",
    "Calibri",
    "Arial",
]


def normalize_font(name: str) -> str:
    """Nettoie un nom de police (espaces) ; retourne la police par défaut (Times New Roman) si le nom est vide."""
    name = (name or "").strip()
    return name or DEFAULT_FONT
