"""Backups d'un cocon : freezes dans `backups/<id>/` (copie de project.json + documents/) indexés dans `backups/index.json`."""

import json
import shutil
import uuid
from datetime import datetime
from pathlib import Path

BACKUPS_DIR = "backups"
INDEX_FILE = "index.json"


def backups_dir(root: str | Path) -> Path:
    """Retourne le chemin du dossier `backups/` du cocon."""
    return Path(root) / BACKUPS_DIR


def index_path(root: str | Path) -> Path:
    """Retourne le chemin du fichier d'index `backups/index.json`."""
    return backups_dir(root) / INDEX_FILE


def list_backups(root: str | Path) -> list:
    """Retourne la liste des entrées de backups (dicts avec id/label/created), la plus récente d'abord."""
    path = index_path(root)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    return [entry for entry in data if isinstance(entry, dict) and entry.get("id")]


def _write_index(root: str | Path, entries: list) -> None:
    """Réécrit le fichier d'index des backups."""
    backups_dir(root).mkdir(parents=True, exist_ok=True)
    index_path(root).write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def _copy_project_into(root: str | Path, dest: Path) -> None:
    """Copie project.json + documents/ du cocon vers le dossier dest (freeze)."""
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(root) / "project.json", dest / "project.json")
    documents = Path(root) / "documents"
    if documents.exists():
        shutil.copytree(documents, dest / "documents")


def create_backup(root: str | Path, label: str = "") -> dict:
    """Fige l'état actuel du projet dans un nouveau backup et retourne son entrée d'index."""
    bid = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    _copy_project_into(root, backups_dir(root) / bid)
    entries = list_backups(root)
    entry = {
        "id": bid,
        "label": label or bid,
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    entries.insert(0, entry)
    _write_index(root, entries)
    return entry


def override_backup(root: str | Path, bid: str, label: str = "") -> None:
    """Écrase le contenu d'un backup existant par l'état actuel du projet (éventuellement renommé)."""
    dest = backups_dir(root) / bid
    if (dest / "documents").exists():
        shutil.rmtree(dest / "documents")
    if (dest / "project.json").exists():
        (dest / "project.json").unlink()
    _copy_project_into(root, dest)
    entries = list_backups(root)
    for entry in entries:
        if entry["id"] == bid:
            if label:
                entry["label"] = label
            entry["created"] = datetime.now().isoformat(timespec="seconds")
    _write_index(root, entries)


def delete_backup(root: str | Path, bid: str) -> None:
    """Supprime définitivement un backup (dossier + entrée d'index)."""
    entries = [entry for entry in list_backups(root) if entry["id"] != bid]
    shutil.rmtree(backups_dir(root) / bid, ignore_errors=True)
    _write_index(root, entries)


def create_project_from_backup(root: str | Path, bid: str, dest: str | Path) -> str | Path | None:
    """Crée un nouveau cocon copié depuis un backup ; retourne dest ou None si le backup est invalide."""
    source = backups_dir(root) / bid
    if not (source / "project.json").exists():
        return None
    shutil.copytree(source, dest, dirs_exist_ok=True)
    return dest


def backup_dir_path(root: str | Path, bid: str) -> Path:
    """Retourne le chemin du dossier d'un backup."""
    return backups_dir(root) / bid


def read_backup_data(root: str | Path, bid: str) -> dict | None:
    """Lit le project.json d'un backup (données figées) ; None si illisible."""
    path = backup_dir_path(root, bid) / "project.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (TypeError, ValueError):
        return None
