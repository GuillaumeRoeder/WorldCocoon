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
    """Copie tout le cocon vers le dossier dest (freeze) : project.json, documents/, board/ (canvas),
    user.dic, stats/… — tout sauf le dossier backups/ lui-même (et les __pycache__)."""
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        Path(root), dest, dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("backups", "__pycache__"),
    )


def create_backup(root: str | Path, label: str = "", auto: bool = False) -> dict:
    """Fige l'état actuel du projet dans un nouveau backup et retourne son entrée d'index.

    Un backup auto (`auto=True`) porte le marqueur « auto » et un label « Auto — <date> » :
    il est reconnaissable et seul ce type de backup est concerné par la rotation (prune)."""
    bid = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    _copy_project_into(root, backups_dir(root) / bid)
    created = datetime.now().isoformat(timespec="seconds")
    entries = list_backups(root)
    entry = {
        "id": bid,
        "label": label or (f"Auto — {created[:16]}" if auto else bid),
        "created": created,
    }
    if auto:
        entry["auto"] = True
    entries.insert(0, entry)
    _write_index(root, entries)
    return entry


def list_auto_backups(root: str | Path) -> list:
    """Retourne uniquement les backups automatiques (marqueur « auto »), les plus récents d'abord."""
    return [entry for entry in list_backups(root) if entry.get("auto")]


def prune_auto_backups(root: str | Path, max_auto: int) -> int:
    """Rotation : supprime les backups auto au-delà des `max_auto` plus récents (les plus vieux d'abord).

    Seuls les backups marqués « auto » sont supprimés ; les backups manuels ne sont JAMAIS touchés.
    Retourne le nombre de backups auto supprimés."""
    try:
        max_auto = max(1, int(max_auto))
    except (TypeError, ValueError):
        max_auto = 1
    autos = list_auto_backups(root)  # plus récent d'abord (insert(0) à la création)
    doomed = autos[max_auto:]
    for entry in doomed:
        delete_backup(root, entry["id"])
    return len(doomed)


def maybe_auto_backup(root: str | Path, save_count: int, every: int, max_auto: int) -> dict | None:
    """Crée un backup auto si `save_count` est un multiple de `every` (every >= 1), puis applique la rotation.

    Retourne l'entrée créée, ou None si aucune sauvegarde ne déclenche de backup auto."""
    try:
        every = int(every)
    except (TypeError, ValueError):
        every = 0
    if every < 1 or save_count < 1 or save_count % every != 0:
        return None
    entry = create_backup(root, auto=True)
    prune_auto_backups(root, max_auto)
    return entry


def override_backup(root: str | Path, bid: str, label: str = "") -> None:
    """Écrase le contenu d'un backup existant par l'état actuel du projet (éventuellement renommé)."""
    dest = backups_dir(root) / bid
    shutil.rmtree(dest, ignore_errors=True)  # on repart d'un dossier vierge (pas de fichiers fantômes)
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
