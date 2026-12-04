"""Vérification de mises à jour (v2) : interroge l'API GitHub des releases publiques du dépôt
(HTTPS, sans authentification) et compare le tag `vX.Y.Z` à la version embarquée.
Mode manuel uniquement : Cocoon notifie et ouvre la page des releases, ne télécharge rien.
Backend pur (urllib), testable hors UI en mockant urlopen."""

import json
import re
import ssl
import urllib.request

try:
    import certifi  # certificats CA embarqués (utile en binaire PyInstaller / Linux minimal)
    _CAFILE = certifi.where()
except ImportError:
    _CAFILE = None

RELEASES_API = "https://api.github.com/repos/GuillaumeRoeder/WorldCocoon/releases/latest"
RELEASES_PAGE = "https://github.com/GuillaumeRoeder/WorldCocoon/releases"
RELEASES_ATOM = "https://github.com/GuillaumeRoeder/WorldCocoon/releases.atom"  # fallback sans token, peu rate-limite
_TIMEOUT = 10
_TAG_RE = re.compile(r"v\d+(?:\.\d+)+")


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
    Retourne {tag, name, url, assets}, ou None si tout échoue."""
    try:
        data = json.loads(_fetch(RELEASES_API, timeout).decode("utf-8"))
        return {
            "tag": str(data.get("tag_name") or ""),
            "name": str(data.get("name") or ""),
            "url": str(data.get("html_url") or RELEASES_PAGE),
            "assets": [str(a.get("name") or "") for a in data.get("assets", [])],
        }
    except Exception:
        return _latest_from_atom(timeout)
