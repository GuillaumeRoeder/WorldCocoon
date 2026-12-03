"""Board visuel du projet (v1.7) : les images sont copiées dans `board/` à la racine du cocon et référencées
dans `project.json` (`board` : liste de {id, file, x, y, scale}) — le cocon reste un simple dossier copiable.
Backend pur (aucun widget Qt), testable hors UI."""

import shutil
import uuid
from pathlib import Path

BOARD_DIR = "board"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg"}


def board_dir(root: str | Path) -> Path:
    """Retourne le chemin du dossier `board/` du cocon."""
    return Path(root) / BOARD_DIR


def list_images(data: dict) -> list:
    """Retourne la liste des entrées du board (dicts {id, file, x, y, scale}), liste vide par défaut."""
    return data.setdefault("board", [])


def get_image(data: dict, image_id: str) -> dict | None:
    """Retourne l'entrée du board portant l'id, ou None."""
    for entry in list_images(data):
        if entry["id"] == image_id:
            return entry
    return None


def add_image(root: str | Path, data: dict, src: str | Path) -> dict:
    """Copie l'image `src` dans `board/<id>.<ext>` du cocon, ajoute l'entrée {id, file, x, y, scale} à `board`
    (position 0,0 et échelle 1 par défaut) et retourne l'entrée créée."""
    src = Path(src)
    ext = src.suffix.lower()
    if ext not in IMAGE_EXTS:
        ext = ".png"
    image_id = uuid.uuid4().hex[:12]
    dest_dir = board_dir(root)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{image_id}{ext}"
    shutil.copy2(src, dest)
    entry = {"id": image_id, "file": dest.name, "x": 0.0, "y": 0.0, "scale": 1.0}
    list_images(data).append(entry)
    return entry


def remove_image(root: str | Path, data: dict, image_id: str) -> bool:
    """Supprime l'entrée du board et son fichier `board/<file>` ; retourne True si l'entrée existait."""
    entry = get_image(data, image_id)
    if entry is None:
        return False
    list_images(data).remove(entry)
    path = board_dir(root) / entry["file"]
    if path.exists():
        path.unlink()
    return True


def set_image_geom(data: dict, image_id: str, x: float | None = None, y: float | None = None, scale: float | None = None) -> bool:
    """Met à jour la position (x, y) et/ou l'échelle d'une entrée du board ; retourne True si trouvée."""
    entry = get_image(data, image_id)
    if entry is None:
        return False
    if x is not None:
        entry["x"] = float(x)
    if y is not None:
        entry["y"] = float(y)
    if scale is not None:
        entry["scale"] = max(0.05, float(scale))
    return True
