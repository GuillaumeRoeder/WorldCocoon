"""Export/import d'un cocon entier en archive `.cocoon` (zip) : transfert sur une autre machine, 100 % local.

Archive = zip du cocon à la racine : `project.json`, `documents/`, `stats.json` (si présent), `backups/` en option.
Protection zip-slip à l'extraction : chaque chemin membre est validé (relatif, sans `..`, sans absolu).
Aucune widget Qt ici : ce module est testable hors interface.
"""

import json
import shutil
import zipfile
from pathlib import Path

from . import storage

ARCHIVE_SUFFIX = ".cocoon"
STATS_FILE = "stats.json"
BACKUPS_DIR = "backups"


def _member_dest(dest: Path, name: str) -> Path | None:
    """Retourne le chemin d'extraction sûr d'un membre d'archive sous dest ; None si le chemin est dangereux."""
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        return None
    parts = [part for part in normalized.split("/") if part not in ("", ".")]
    if not parts or any(part == ".." for part in parts):
        return None
    target = dest.joinpath(*parts)
    resolved = target.resolve()
    if resolved != dest.resolve() and dest.resolve() not in resolved.parents:
        return None
    return target


def export_project(root: str | Path, path: str | Path, include_backups: bool = False) -> Path:
    """Écrit l'archive `.cocoon` du cocon (project.json + documents/ + stats.json, backups/ si demandé) ; retourne le chemin final."""
    root = Path(root)
    if not storage.project_file(root).exists():
        raise FileNotFoundError(f"pas de cocon dans {root}")
    path = Path(path)
    if path.suffix != ARCHIVE_SUFFIX:
        path = path.with_suffix(ARCHIVE_SUFFIX)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(storage.project_file(root), storage.PROJECT_FILE)
        documents = storage.documents_dir(root)
        if documents.exists():
            for doc in sorted(documents.iterdir()):
                if doc.is_file():
                    archive.write(doc, f"{storage.DOCUMENTS_DIR}/{doc.name}")
        stats_file = root / STATS_FILE
        if stats_file.is_file():
            archive.write(stats_file, STATS_FILE)
        if include_backups:
            backups = root / BACKUPS_DIR
            if backups.is_dir():
                for item in sorted(backups.rglob("*")):
                    if item.is_file():
                        archive.write(item, f"{BACKUPS_DIR}/{item.relative_to(backups).as_posix()}")
    return path


def import_project(archive: str | Path, dest: str | Path) -> Path | None:
    """Extrait une archive `.cocoon` dans dest (créé si besoin) avec protection zip-slip ; retourne dest, ou None si l'archive est invalide."""
    archive = Path(archive)
    dest = Path(dest)
    if not archive.is_file() or not zipfile.is_zipfile(archive):
        return None
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
        if storage.PROJECT_FILE not in names:
            return None
        try:
            data = json.loads(zf.read(storage.PROJECT_FILE).decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return None
        if not isinstance(data, dict) or "format" not in data:
            return None
        targets = []
        for name in names:
            target = _member_dest(dest, name)
            if target is None:
                return None
            targets.append((name, target))
        dest.mkdir(parents=True, exist_ok=True)
        for name, target in targets:
            if name.endswith("/"):
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(name) as src, target.open("wb") as out:
                shutil.copyfileobj(src, out)
    return dest
