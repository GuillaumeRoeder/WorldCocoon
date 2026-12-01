"""Liste des projets récents (persistée globalement via QSettings, max 10 entrées)."""

import json

from PySide6.QtCore import QSettings

MAX_RECENTS = 10


def _settings() -> QSettings:
    """Retourne l'objet QSettings global de l'application."""
    return QSettings("WorldCocoon", "Cocoon")


def load_recents() -> list:
    """Charge la liste des récents (dicts path/name) ; liste vide si absente ou illisible."""
    raw = _settings().value("recents", "[]")
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return [item for item in data if isinstance(item, dict) and item.get("path")]


def add_recent(path: str, name: str) -> None:
    """Ajoute (ou remonte en tête) un projet dans les récents, plafonné à MAX_RECENTS."""
    recents = [item for item in load_recents() if item.get("path") != path]
    recents.insert(0, {"path": path, "name": name})
    del recents[MAX_RECENTS:]
    _settings().setValue("recents", json.dumps(recents, ensure_ascii=False))


def remove_recent(path: str) -> None:
    """Retire un projet de la liste des récents."""
    recents = [item for item in load_recents() if item.get("path") != path]
    _settings().setValue("recents", json.dumps(recents, ensure_ascii=False))
