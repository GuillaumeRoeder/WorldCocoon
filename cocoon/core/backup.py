import json
import shutil
import uuid
from datetime import datetime
from pathlib import Path

BACKUPS_DIR = "backups"
INDEX_FILE = "index.json"


def backups_dir(root):
    return Path(root) / BACKUPS_DIR


def index_path(root):
    return backups_dir(root) / INDEX_FILE


def list_backups(root):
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


def _write_index(root, entries):
    backups_dir(root).mkdir(parents=True, exist_ok=True)
    index_path(root).write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def _copy_project_into(root, dest):
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(Path(root) / "project.json", dest / "project.json")
    documents = Path(root) / "documents"
    if documents.exists():
        shutil.copytree(documents, dest / "documents")


def create_backup(root, label=""):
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


def override_backup(root, bid, label=""):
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


def delete_backup(root, bid):
    entries = [entry for entry in list_backups(root) if entry["id"] != bid]
    shutil.rmtree(backups_dir(root) / bid, ignore_errors=True)
    _write_index(root, entries)


def create_project_from_backup(root, bid, dest):
    source = backups_dir(root) / bid
    if not (source / "project.json").exists():
        return None
    shutil.copytree(source, dest, dirs_exist_ok=True)
    return dest


def apply_backup(root, bid):
    source = backups_dir(root) / bid
    if not (source / "project.json").exists():
        return False
    root = Path(root)
    documents = root / "documents"
    if documents.exists():
        shutil.rmtree(documents)
    shutil.copy2(source / "project.json", root / "project.json")
    if (source / "documents").exists():
        shutil.copytree(source / "documents", documents)
    return True
