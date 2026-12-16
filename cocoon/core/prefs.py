"""Préférences globales d'autocomplétion (QSettings) : activation + seuil en lettres (défaut 2)."""

from PySide6.QtCore import QSettings


def ac_enabled() -> bool:
    """True si l'autocomplétion est activée (True par défaut)."""
    return bool(QSettings("WorldCocoon", "Cocoon").value("autocomplete_enabled", True, type=bool))


def set_ac_enabled(enabled: bool) -> None:
    """Active/désactive l'autocomplétion (persisté globalement)."""
    QSettings("WorldCocoon", "Cocoon").setValue("autocomplete_enabled", bool(enabled))


def ac_min_chars() -> int:
    """Seuil de déclenchement de l'autocomplétion en nombre de lettres (2 par défaut, borné 1–10)."""
    try:
        return max(1, min(10, int(QSettings("WorldCocoon", "Cocoon").value("autocomplete_min_chars", 2))))
    except (TypeError, ValueError):
        return 2


def set_ac_min_chars(n: int) -> None:
    """Persiste le seuil de l'autocomplétion (borné 1–10)."""
    try:
        n = max(1, min(10, int(n)))
    except (TypeError, ValueError):
        return
    QSettings("WorldCocoon", "Cocoon").setValue("autocomplete_min_chars", n)


def ui_scale() -> float:
    """Retourne le facteur de zoom global de l'interface (1.0 par défaut, borné 0.5–2.0)."""
    try:
        return max(0.5, min(2.0, float(QSettings("WorldCocoon", "Cocoon").value("ui_scale", 1.0))))
    except (TypeError, ValueError):
        return 1.0


def set_ui_scale(scale: float) -> None:
    """Persiste le facteur de zoom global de l'interface (borné 0.5–2.0)."""
    try:
        scale = max(0.5, min(2.0, float(scale)))
    except (TypeError, ValueError):
        return
    QSettings("WorldCocoon", "Cocoon").setValue("ui_scale", scale)


def check_updates() -> bool:
    """True si la vérification de mises à jour au démarrage est activée (True par défaut)."""
    return bool(QSettings("WorldCocoon", "Cocoon").value("check_updates", True, type=bool))



def get_value(key: str, default=None):
    """Valeur persistée globale libre (QSettings), ou `default` si absente."""
    return QSettings("WorldCocoon", "Cocoon").value(key, default)


def set_value(key: str, value) -> None:
    """Persiste une valeur globale libre (QSettings)."""
    QSettings("WorldCocoon", "Cocoon").setValue(key, value)
