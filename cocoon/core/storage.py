import json
from pathlib import Path

PROJECT_FILE = "project.json"
DOCUMENTS_DIR = "documents"
FORMAT_VERSION = 1


def project_file(root):
    return Path(root) / PROJECT_FILE


def documents_dir(root):
    return Path(root) / DOCUMENTS_DIR


def document_path(root, doc_id):
    return documents_dir(root) / f"{doc_id}.html"


def load_project(root):
    path = project_file(root)
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_project(root, data):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    documents_dir(root).mkdir(parents=True, exist_ok=True)
    data["format"] = FORMAT_VERSION
    with project_file(root).open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


def create_project(root, name, language):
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


def read_document(root, doc_id):
    path = document_path(root, doc_id)
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def write_document(root, doc_id, html):
    documents_dir(root).mkdir(parents=True, exist_ok=True)
    document_path(root, doc_id).write_text(html, encoding="utf-8")
