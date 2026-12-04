"""Vérification de mises à jour (v2) : interroge l'API GitHub des releases publiques du dépôt
(HTTPS, sans authentification) et compare le tag `vX.Y.Z` à la version embarquée.
Mode manuel uniquement : Cocoon notifie et ouvre la page des releases, ne télécharge rien.
Backend pur (urllib), testable hors UI en mockant urlopen."""

import json
import re
import urllib.request

RELEASES_API = "https://api.github.com/repos/GuillaumeRoeder/WorldCocoon/releases/latest"
RELEASES_PAGE = "https://github.com/GuillaumeRoeder/WorldCocoon/releases"
_TIMEOUT = 8


def parse_version(tag: str) -> tuple:
    """Parse un tag 'v1.7.4' (ou '1.7.4') en tuple d'entiers (1, 7, 4) ; (0,) si illisible."""
    m = re.match(r"v?(\d+(?:\.\d+)*)", str(tag or "").strip())
    if not m:
        return (0,)
    return tuple(int(p) for p in m.group(1).split("."))


def is_newer(tag: str, current: str) -> bool:
    """True si le tag `tag` est strictement plus récent que la version `current`."""
    return parse_version(tag) > parse_version(current)


def latest_release(timeout: int = _TIMEOUT) -> dict | None:
    """Retourne {tag, name, url, assets:[noms]} de la dernière release GitHub, ou None si indisponible."""
    req = urllib.request.Request(RELEASES_API, headers={"Accept": "application/vnd.github+json", "User-Agent": "Cocoon"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return {
        "tag": str(data.get("tag_name") or ""),
        "name": str(data.get("name") or ""),
        "url": str(data.get("html_url") or RELEASES_PAGE),
        "assets": [str(a.get("name") or "") for a in data.get("assets", [])],
    }
