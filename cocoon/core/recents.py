import json

from PySide6.QtCore import QSettings

MAX_RECENTS = 10


def _settings():
    return QSettings("WorldCocoon", "Cocoon")


def load_recents():
    raw = _settings().value("recents", "[]")
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return [item for item in data if isinstance(item, dict) and item.get("path")]


def add_recent(path, name):
    recents = [item for item in load_recents() if item.get("path") != path]
    recents.insert(0, {"path": path, "name": name})
    del recents[MAX_RECENTS:]
    _settings().setValue("recents", json.dumps(recents, ensure_ascii=False))


def remove_recent(path):
    recents = [item for item in load_recents() if item.get("path") != path]
    _settings().setValue("recents", json.dumps(recents, ensure_ascii=False))
