"""Vérification et téléchargement de mises à jour : interroge l'API GitHub des releases publiques
du dépôt (HTTPS, sans authentification), compare le tag `vX.Y.Z` à la version embarquée, et peut
télécharger le binaire adapté à la plateforme courante pour un remplacement au prochain démarrage.
Backend pur (urllib), testable hors UI en mockant urlopen."""

import json
import os
import platform
import re
import shutil
import ssl
import sys
import urllib.request
from pathlib import Path

try:
    import certifi  # certificats CA embarqués (utile en binaire PyInstaller / Linux minimal)
    _CAFILE = certifi.where()
except ImportError:
    _CAFILE = None

RELEASES_API = "https://api.github.com/repos/GuillaumeRoeder/WorldCoccon/releases/latest"
RELEASES_PAGE = "https://github.com/GuillaumeRoeder/WorldCoccon/releases"
RELEASES_ATOM = "https://github.com/GuillaumeRoeder/WorldCoccon/releases.atom"  # fallback sans token, peu rate-limite
_TIMEOUT = 10
_DOWNLOAD_TIMEOUT = 120
_TAG_RE = re.compile(r"v\d+(?:\.\d+)+")
_CHUNK = 64 * 1024


def parse_version(tag: str) -> tuple:
    """Parse un tag 'v1.7.4' (ou '1.7.4') en tuple d'entiers (1, 7, 4) ; (0,) si illisible."""
    m = re.match(r"v?(\d+(?:\.\d+)*)", str(tag or "").strip())
    if not m:
        return (0,)
    return tuple(int(p) for p in m.group(1).split("."))


def is_newer(tag: str, current: str) -> bool:
    """True si le tag `tag` est strictement plus récent que la version `current`."""
    return parse_version(tag) > parse_version(current)


def _fetch(url: str, timeout: int) -> bytes:
    """GET HTTPS avec User-Agent et contexte SSL (certifi si dispo, sinon certificats système)."""
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json, application/atom+xml", "User-Agent": "Cocoon"})
    ctx = ssl.create_default_context(cafile=_CAFILE) if _CAFILE else ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return resp.read()


def _latest_from_atom(timeout: int) -> dict | None:
    """Fallback : lit le flux Atom public des releases (github.com, sans token) et extrait le 1er tag vX.Y.Z."""
    try:
        xml = _fetch(RELEASES_ATOM, timeout).decode("utf-8", "replace")
    except Exception:
        return None
    m = _TAG_RE.search(xml)
    if not m:
        return None
    return {"tag": m.group(0), "name": "", "url": RELEASES_PAGE, "assets": []}


def latest_release(timeout: int = _TIMEOUT) -> dict | None:
    """Dernière release publiée : API GitHub d'abord, puis fallback sur le flux Atom public en cas
    d'échec (rate limit 60/h sans token sur api.github.com, ou domaine bloqué côté client).
    Retourne {tag, name, url, assets: [{name, url}]}, ou None si tout échoue."""
    try:
        data = json.loads(_fetch(RELEASES_API, timeout).decode("utf-8"))
        return {
            "tag": str(data.get("tag_name") or ""),
            "name": str(data.get("name") or ""),
            "url": str(data.get("html_url") or RELEASES_PAGE),
            "assets": [
                {"name": str(a.get("name") or ""), "url": str(a.get("browser_download_url") or "")}
                for a in data.get("assets", [])
            ],
        }
    except Exception:
        return _latest_from_atom(timeout)


def current_platform_asset_name() -> str | None:
    """Nom de l'asset attendu pour la plateforme courante, ou None si la plateforme n'est pas supportée.

    - Windows 64 bits  → « Cocoon-windows-x64-setup.exe » (installateur Inno Setup) ou « Cocoon-windows-x64.exe »
    - Linux x86_64     → « Cocoon-linux-x86_64.AppImage »
    """
    system = platform.system()
    machine = platform.machine().lower()
    if system == "Windows":
        if machine in ("amd64", "x86_64"):
            return "Cocoon-windows-x64-setup.exe"
        return None
    if system == "Linux":
        if machine in ("x86_64", "amd64"):
            return "Cocoon-linux-x86_64.AppImage"
        return None
    return None


def find_asset_url(release: dict, asset_name: str | None = None) -> str | None:
    """Retourne l'URL de téléchargement de l'asset correspondant à la plateforme courante.

    Si `asset_name` est None, utilise `current_platform_asset_name()`. Essaie aussi les variantes
    (setup.exe puis .exe pour Windows, AppImage puis binaire brut pour Linux)."""
    if asset_name is None:
        asset_name = current_platform_asset_name()
    if not asset_name:
        return None
    candidates = [asset_name]
    if asset_name.endswith("-setup.exe"):
        candidates.append(asset_name.replace("-setup.exe", ".exe"))
    elif asset_name.endswith(".AppImage"):
        candidates.append(asset_name.replace(".AppImage", ""))
    for asset in release.get("assets", []):
        if asset.get("name") in candidates and asset.get("url"):
            return asset["url"]
    return None


def download_asset(url: str, dest: Path, progress_cb=None, timeout: int = _DOWNLOAD_TIMEOUT) -> bool:
    """Télécharge `url` vers `dest` (écrit d'abord dans un fichier temporaire `.part` puis renommé).

    `progress_cb(received, total)` est appelé périodiquement (total peut être None si inconnu).
    Retourne True en cas de succès, False sinon (le fichier partiel est supprimé)."""
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Cocoon"})
        ctx = ssl.create_default_context(cafile=_CAFILE) if _CAFILE else ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            total = resp.headers.get("Content-Length")
            total = int(total) if total and total.isdigit() else None
            received = 0
            with open(tmp, "wb") as f:
                while True:
                    chunk = resp.read(_CHUNK)
                    if not chunk:
                        break
                    f.write(chunk)
                    received += len(chunk)
                    if progress_cb is not None:
                        progress_cb(received, total)
        os.replace(tmp, dest)
        return True
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            pass
        return False


def _running_executable() -> Path | None:
    """Chemin de l'exécutable courant (sys.executable en mode gelé PyInstaller, argv[0] sinon)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve()
    return None


def prepare_update(download_url: str, progress_cb=None) -> Path | None:
    """Télécharge la nouvelle version à côté de l'exécutable courant sous `<nom>.new`.

    Retourne le chemin du fichier téléchargé, ou None si échec / mode non gelé (dev)."""
    exe = _running_executable()
    if exe is None:
        return None
    dest = exe.with_suffix(exe.suffix + ".new")
    if not download_asset(download_url, dest, progress_cb=progress_cb):
        return None
    return dest


def apply_pending_update() -> bool:
    """Au démarrage : si un fichier `<exe>.new` existe à côté de l'exécutable, remplace l'ancien.

    - Windows : renomme l'ancien en `<exe>.old` puis copie `.new` à la place (os.replace échoue
      sur un .exe verrouillé, la copie est plus sûre ; le `.old` est supprimé au prochain run).
    - Linux (AppImage) : os.replace direct fonctionne.
    Retourne True si une mise à jour a été appliquée."""
    exe = _running_executable()
    if exe is None:
        return False
    new_file = exe.with_suffix(exe.suffix + ".new")
    old_file = exe.with_suffix(exe.suffix + ".old")
    if not new_file.exists():
        # Nettoyage d'un éventuel .old laissé par une exécution précédente
        try:
            old_file.unlink(missing_ok=True)
        except Exception:
            pass
        return False
    try:
        if platform.system() == "Windows":
            try:
                old_file.unlink(missing_ok=True)
            except Exception:
                pass
            os.replace(exe, old_file)
            shutil.copy2(new_file, exe)
            try:
                new_file.unlink(missing_ok=True)
            except Exception:
                pass
        else:
            os.replace(new_file, exe)
            try:
                exe.chmod(0o755)
            except Exception:
                pass
        return True
    except Exception:
        return False
