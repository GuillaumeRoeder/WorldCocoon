"""Stockage disque d'un cocon : `project.json` + `documents/<id>.html`. Aucune widget Qt ici."""

import json
from pathlib import Path

PROJECT_FILE = "project.json"
DOCUMENTS_DIR = "documents"
FORMAT_VERSION = 1


def project_file(root: str | Path) -> Path:
    """Retourne le chemin du fichier `project.json` à la racine du cocon."""
    return Path(root) / PROJECT_FILE


INVALID_FOLDER_CHARS = '<>:"/\\|?*'


def sanitize_folder_name(name: str) -> str:
    """Nettoie un nom de projet pour en faire un nom de dossier sûr : séparateurs et caractères interdits Windows remplacés par « _ », points de début/fin retirés ; repli « Cocoon » si vide."""
    cleaned = "".join("_" if c in INVALID_FOLDER_CHARS else c for c in name).strip().strip(".").strip()
    return cleaned or "Cocoon"


def documents_dir(root: str | Path) -> Path:
    """Retourne le chemin du dossier `documents/` du cocon."""
    return Path(root) / DOCUMENTS_DIR


def document_path(root: str | Path, doc_id: str) -> Path:
    """Retourne le chemin du fichier HTML d'un document (`documents/<id>.html`)."""
    return documents_dir(root) / f"{doc_id}.html"


def load_project(root: str | Path) -> dict | None:
    """Charge et retourne le dict du projet, ou None si le dossier n'est pas un cocon."""
    path = project_file(root)
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_project(root: str | Path, data: dict) -> None:
    """Écrit `project.json` (avec le numéro de format) à la racine du cocon."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    documents_dir(root).mkdir(parents=True, exist_ok=True)
    data["format"] = FORMAT_VERSION
    with project_file(root).open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


def create_project(root: str | Path, name: str, language: str) -> dict:
    """Crée la structure d'un nouveau cocon (dossier + project.json) et retourne le dict initial."""
    data = {
        "name": name,
        "language": language,
        "save_mode": "auto",
        "stickers": [],
        "tree": [],
        "trash": [],
        "notes": {},
        "wiki": [],
        "wiki_trash": [],
    }
    save_project(root, data)
    return data


def read_document(root: str | Path, doc_id: str) -> str:
    """Lit le HTML d'un document ; chaîne vide si le fichier n'existe pas."""
    path = document_path(root, doc_id)
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def write_document(root: str | Path, doc_id: str, html: str) -> None:
    """Écrit le HTML d'un document sur le disque (crée `documents/` si besoin)."""
    documents_dir(root).mkdir(parents=True, exist_ok=True)
    document_path(root, doc_id).write_text(html, encoding="utf-8")
