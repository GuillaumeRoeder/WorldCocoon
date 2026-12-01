"""Export/import d'un projet entier en archive `.cocoon` (zip du cocon) pour le transférer sur une autre machine.

Testable hors UI : aucune boîte de dialogue ici. Protection anti zip-slip à l'extraction.
"""

import zipfile
from pathlib import Path

ARCHIVE_SUFFIX = ".cocoon"
BACKUPS_DIR_NAME = "backups"


def export_project(root: str | Path, path: str | Path, include_backups: bool = False) -> str:
    """Crée l'archive `.cocoon` (zip) du cocon : project.json + documents/ + stats.json ; `backups/` exclu sauf si include_backups.

    Retourne le chemin réellement écrit (suffixe `.cocoon` ajouté si absent).
    """
    root = Path(root)
    path = str(path)
    if not path.endswith(ARCHIVE_SUFFIX):
        path += ARCHIVE_SUFFIX
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for item in sorted(root.rglob("*")):
            if item.is_dir():
                continue
            rel = item.relative_to(root)
            if not include_backups and rel.parts and rel.parts[0] == BACKUPS_DIR_NAME:
                continue
            archive.write(item, rel.as_posix())
    return path


def _is_safe_member(dest: Path, member: str) -> bool:
    """Protection anti zip-slip : le chemin membre résolu doit rester strictement dans le dossier de destination."""
    target = (dest / member).resolve()
    return target == dest or dest.resolve() in target.parents


def import_project(archive_path: str | Path, dest_dir: str | Path) -> str | None:
    """Extrait une archive `.cocoon` dans dest_dir et retourne dest_dir ; retourne None si l'archive est invalide
    (fichier absent, pas un zip, `project.json` manquant à la racine, ou membre dangereux hors de la destination)."""
    archive_path = Path(archive_path)
    dest = Path(dest_dir)
    if not archive_path.exists() or not zipfile.is_zipfile(archive_path):
        return None
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if "project.json" not in names:
            return None
        for name in names:
            if not _is_safe_member(dest, name):
                return None
        archive.extractall(dest)
    if not (dest / "project.json").exists():
        return None
    return str(dest)
