"""Synchro cloud d'un cocon (v2) : configuration par projet dans `project.json` (`cloud`),
id unique de projet (`cloud_id`), chiffrement côté client (AES-256-GCM, clé dérivée du code
optionnel via PBKDF2) et push/pull vers un dossier cloud (ex. dossier synchronisé Dropbox/Drive).

Backend pur (aucun widget Qt), testable hors UI. Si aucun code n'est configuré, les fichiers
sont poussés en clair (choix assumé de l'utilisateur, le cloud voit le contenu).
"""

import base64
import hashlib
import json
import os
import shutil
import uuid
from pathlib import Path

CLOUD_KEY = "cloud"  # clé dans project.json : {"provider": "local", "path": ..., "code": ...}
CLOUD_ID_KEY = "cloud_id"  # id unique du projet (indépendant du nom, qui peut être dupliqué)

PROVIDER_LOCAL = "local"  # dossier local synchronisé par le client du fournisseur (Dropbox, Drive…)
PROVIDERS = [PROVIDER_LOCAL]

MANIFEST_NAME = "manifest.json.enc"  # manifest chiffré à la racine du dossier cloud du projet
ENC_SUFFIX = ".enc"

_KDF_ITERATIONS = 600_000
_SALT_SIZE = 16
_NONCE_SIZE = 12


def get_cloud_id(data: dict) -> str:
    """Retourne l'id unique cloud du projet, en le créant si absent (persisté par l'appelant)."""
    cid = data.get(CLOUD_ID_KEY)
    if not cid:
        cid = uuid.uuid4().hex
        data[CLOUD_ID_KEY] = cid
    return cid


def get_cloud_config(data: dict) -> dict | None:
    """Retourne la config cloud du projet {provider, path, code}, ou None si non configurée."""
    cfg = data.get(CLOUD_KEY)
    if not cfg or not cfg.get("path"):
        return None
    return cfg


def set_cloud_config(data: dict, provider: str, path: str, code: str = "") -> dict:
    """Définit la config cloud du projet (et l'id unique) ; retourne la config écrite."""
    if provider not in PROVIDERS:
        provider = PROVIDER_LOCAL
    cfg = {"provider": provider, "path": str(path), "code": code or ""}
    data[CLOUD_KEY] = cfg
    get_cloud_id(data)
    return cfg


def _derive_key(code: str, project_id: str, salt: bytes) -> bytes:
    """Dérive une clé AES-256 depuis le code + id projet + sel (PBKDF2-HMAC-SHA256)."""
    return hashlib.pbkdf2_hmac("sha256", (code + "|" + project_id).encode("utf-8"), salt, _KDF_ITERATIONS, dklen=32)


def encrypt_bytes(data: bytes, code: str, project_id: str) -> bytes:
    """Chiffre `data` (AES-256-GCM) avec une clé dérivée du `code` + `project_id`.
    Format : b"COC1" + sel(16) + nonce(12) + ciphertext+tag. Si `code` est vide, retourne None (clair)."""
    if not code:
        return None
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    salt = os.urandom(_SALT_SIZE)
    nonce = os.urandom(_NONCE_SIZE)
    key = _derive_key(code, project_id, salt)
    ct = AESGCM(key).encrypt(nonce, data, None)
    return b"COC1" + salt + nonce + ct


def decrypt_bytes(blob: bytes, code: str, project_id: str) -> bytes:
    """Déchiffre un blob produit par encrypt_bytes. Lève ValueError si code erroné ou blob corrompu."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    if not blob.startswith(b"COC1"):
        raise ValueError("format chiffré inconnu")
    salt = blob[4:4 + _SALT_SIZE]
    nonce = blob[4 + _SALT_SIZE:4 + _SALT_SIZE + _NONCE_SIZE]
    ct = blob[4 + _SALT_SIZE + _NONCE_SIZE:]
    key = _derive_key(code, project_id, salt)
    try:
        return AESGCM(key).decrypt(nonce, ct, None)
    except Exception:
        raise ValueError("code erroné ou données corrompues")


def cloud_project_dir(cfg: dict, project_id: str) -> Path:
    """Dossier cloud du projet : <path du fournisseur>/<cloud_id> (l'id unique isole les homonymes)."""
    return Path(cfg["path"]) / project_id


def _iter_project_files(root: str | Path) -> list:
    """Liste les fichiers du cocon à synchroniser (relatifs à la racine), triés."""
    root = Path(root)
    files = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and "backups" not in p.relative_to(root).parts:
            files.append(p.relative_to(root).as_posix())
    return files


def push_project(root: str | Path, data: dict) -> dict:
    """Pousse le cocon vers le dossier cloud configuré (chiffré si un code est défini).

    Retourne {"pushed": nb_fichiers, "encrypted": bool}. Lève ValueError si pas de config cloud.
    """
    cfg = get_cloud_config(data)
    if cfg is None:
        raise ValueError("cloud non configuré pour ce projet")
    project_id = get_cloud_id(data)
    code = cfg.get("code") or ""
    dest = cloud_project_dir(cfg, project_id)
    dest.mkdir(parents=True, exist_ok=True)
    root = Path(root)
    manifest = {"project_id": project_id, "files": []}
    for rel in _iter_project_files(root):
        raw = (root / rel).read_bytes()
        blob = encrypt_bytes(raw, code, project_id)
        out = dest / (rel + ENC_SUFFIX) if blob is not None else dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(blob if blob is not None else raw)
        manifest["files"].append({"path": rel, "sha256": hashlib.sha256(raw).hexdigest(), "encrypted": blob is not None})
    mblob = encrypt_bytes(json.dumps(manifest).encode("utf-8"), code, project_id)
    (dest / MANIFEST_NAME).write_bytes(mblob if mblob is not None else json.dumps(manifest).encode("utf-8"))
    return {"pushed": len(manifest["files"]) + 1, "encrypted": bool(code)}


def pull_project(root: str | Path, data: dict, dest_root: str | Path | None = None) -> dict:
    """Récupère la version cloud du projet dans `dest_root` (défaut: la racine du cocon local).

    Retourne {"pulled": nb_fichiers, "encrypted": bool}. Lève ValueError si pas de config,
    FileNotFoundError si aucun manifest cloud, ou ValueError si le code ne déchiffre pas.
    """
    cfg = get_cloud_config(data)
    if cfg is None:
        raise ValueError("cloud non configuré pour ce projet")
    project_id = get_cloud_id(data)
    code = cfg.get("code") or ""
    src = cloud_project_dir(cfg, project_id)
    manifest_path = src / MANIFEST_NAME
    if not manifest_path.exists():
        raise FileNotFoundError(f"aucun projet cloud trouvé dans {src}")
    mblob = manifest_path.read_bytes()
    manifest = json.loads((decrypt_bytes(mblob, code, project_id) if code else mblob).decode("utf-8"))
    dest = Path(dest_root) if dest_root else Path(root)
    count = 0
    for entry in manifest["files"]:
        rel = entry["path"]
        f = src / (rel + ENC_SUFFIX if entry.get("encrypted") else rel)
        if not f.exists():
            continue
        raw = f.read_bytes()
        if entry.get("encrypted"):
            raw = decrypt_bytes(raw, code, project_id)
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError(f"intégrité rompue pour {rel}")
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw)
        count += 1
    return {"pulled": count, "encrypted": bool(code)}


def remove_cloud_copy(data: dict) -> bool:
    """Supprime la copie cloud du projet (si configuré) : on perd alors la connaissance du projet cloud."""
    cfg = get_cloud_config(data)
    if cfg is None:
        return False
    dest = cloud_project_dir(cfg, get_cloud_id(data))
    if dest.exists():
        shutil.rmtree(dest)
    data.pop(CLOUD_KEY, None)
    return True


def encode_code(code: str) -> str:
    """Encode le code d'accès pour affichage stocké (base64) — le code reste lisible en clair dans la config."""
    return base64.b64encode(code.encode("utf-8")).decode("ascii") if code else ""


def decode_code(encoded: str) -> str:
    """Décode un code affiché (base64) ; retourne '' si invalide."""
    try:
        return base64.b64decode(encoded.encode("ascii")).decode("utf-8")
    except Exception:
        return ""
