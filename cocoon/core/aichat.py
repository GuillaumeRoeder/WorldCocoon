"""Chat IA intégré (Mistral) : client HTTP en stdlib uniquement, testable hors UI.

Règles de confidentialité actées :
- la **clé API n'est JAMAIS écrite dans le cocon** (project.json) : elle est stockée dans le trousseau
  système (keyring) si disponible, sinon dans un fichier HORS du cocon (`~/.config/cocoon/keys.json`,
  indexé par chemin du projet) ;
- l'**historique de conversation est éphémère** : géré en mémoire côté UI, jamais persisté.
"""

import json
import urllib.error
import urllib.request
from pathlib import Path

MISTRAL_API_BASE = "https://api.mistral.ai/v1"
DEFAULT_MODEL = "mistral-small-latest"
KEYRING_SERVICE = "cocoon"


class AIChatError(Exception):
    """Erreur du chat IA (réseau, clé invalide, réponse illisible)."""


def _keys_file() -> Path:
    """Fichier de secours des clés, HORS de tout cocon."""
    return Path.home() / ".config" / "cocoon" / "keys.json"


def _keyring_get(root: str) -> str | None:
    """Lit la clé dans le trousseau système ; None si keyring indisponible ou absent."""
    try:
        import keyring

        return keyring.get_password(KEYRING_SERVICE, root)
    except Exception:
        return None


def _keyring_set(root: str, api_key: str) -> bool:
    """Écrit la clé dans le trousseau système ; True si réussi."""
    try:
        import keyring

        keyring.set_password(KEYRING_SERVICE, root, api_key)
        return True
    except Exception:
        return False


def load_credentials(project_root) -> dict:
    """Retourne {'api_key': str, 'model': str} pour le projet (clé vide si absente) — jamais lu dans le cocon."""
    root = str(project_root)
    api_key = _keyring_get(root) or ""
    creds = {"api_key": api_key, "model": DEFAULT_MODEL}
    try:
        data = json.loads(_keys_file().read_text(encoding="utf-8"))
        entry = data.get(root) or {}
        if not creds["api_key"]:
            creds["api_key"] = str(entry.get("api_key") or "")
        if entry.get("model"):
            creds["model"] = str(entry["model"])
    except Exception:
        pass
    return creds


def save_credentials(project_root, api_key: str, model: str) -> None:
    """Persiste la clé et le modèle HORS du cocon : trousseau système d'abord, sinon fichier de secours."""
    root = str(project_root)
    api_key = (api_key or "").strip()
    if api_key and not _keyring_set(root, api_key):
        path = _keys_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            data = {}
        data[root] = {"api_key": api_key, "model": (model or DEFAULT_MODEL).strip() or DEFAULT_MODEL}
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _request_json(url: str, api_key: str, payload: dict | None, timeout: float) -> dict:
    """Requête HTTP JSON (GET si payload None, POST sinon) avec la clé en Bearer ; lève AIChatError sinon."""
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise AIChatError(f"HTTP {exc.code}") from exc
    except Exception as exc:
        raise AIChatError(str(exc)) from exc


def list_models(api_key: str, timeout: float = 10.0) -> list:
    """Liste les modèles Mistral disponibles (valide aussi la clé) ; lève AIChatError si clé invalide/réseau HS."""
    if not api_key.strip():
        raise AIChatError("missing api key")
    data = _request_json(f"{MISTRAL_API_BASE}/models", api_key, None, timeout)
    return sorted(str(m.get("id")) for m in data.get("data", []) if m.get("id"))


def chat(api_key: str, model: str, messages: list, timeout: float = 60.0) -> str:
    """Envoie la conversation (liste de {'role', 'content'}) et retourne le texte de la réponse de l'assistant."""
    if not api_key.strip():
        raise AIChatError("missing api key")
    payload = {
        "model": (model or DEFAULT_MODEL).strip() or DEFAULT_MODEL,
        "messages": messages,
        "stream": False,
    }
    data = _request_json(f"{MISTRAL_API_BASE}/chat/completions", api_key, payload, timeout)
    try:
        return str(data["choices"][0]["message"]["content"])
    except Exception as exc:
        raise AIChatError("réponse illisible") from exc
