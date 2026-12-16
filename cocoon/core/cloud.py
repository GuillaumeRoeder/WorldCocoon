"""Synchro cloud d'un cocon (v2) : configuration par projet dans `project.json` (`cloud`),
id unique de projet (`cloud_id`), chiffrement côté client (AES-256-GCM, clé dérivée du code
optionnel via PBKDF2) et push/pull vers un dossier cloud (ex. dossier synchronisé Dropbox/Drive).

Backend pur (aucun widget Qt), testable hors UI. Si aucun code n'est configuré, les fichiers
sont poussés en clair (choix assumé de l'utilisateur, le cloud voit le contenu).
"""

import hashlib
import json
import os
import secrets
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



# --- Partage par code : un code court identifie un cocon chiffré poussé dans <path cloud>/shares/<CODE>/ ---
# Le code sert AUSSI de mot de passe de chiffrement : sans le code, le contenu est illisible.

SHARES_DIR = "shares"
SHARE_META = "share.json"  # métadonnées en clair (id projet, nom) — le contenu, lui, est chiffré
_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sans I, L, O, 0, 1 (illisibles)


def normalize_share_code(code: str) -> str:
    """Normalise un code saisi : espaces/tirets retirés, majuscules. Ex. 'abcd-efgh' -> 'ABCDEFGH'."""
    return "".join(ch for ch in str(code).upper() if ch in _CODE_ALPHABET)


def generate_share_code() -> str:
    """Génère un code de partage 8 caractères formaté 'XXXX-XXXX' (alphabène sans ambiguïtés)."""
    raw = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))
    return f"{raw[:4]}-{raw[4:]}"


def _share_dir(cloud_path: str | Path, code: str) -> Path:
    return Path(cloud_path) / SHARES_DIR / normalize_share_code(code)


def push_share(root: str | Path, data: dict, code: str | None = None) -> dict:
    """Pousse le cocon dans <dossier cloud>/shares/<CODE>/ chiffré avec le code de partage comme mot de passe.

    Le code est retourné (généré si absent) : c'est la seule clé pour relire le partage.
    Retourne {"code": str, "pushed": int, "encrypted": True}. Lève ValueError si cloud non configuré."""
    cfg = get_cloud_config(data)
    if cfg is None:
        raise ValueError("cloud non configuré pour ce projet")
    project_id = get_cloud_id(data)
    code = normalize_share_code(code or generate_share_code())
    if len(code) < 6:
        raise ValueError("code de partage trop court")
    dest = _share_dir(cfg["path"], code)
    dest.mkdir(parents=True, exist_ok=True)
    root = Path(root)
    manifest = {"project_id": project_id, "name": str(data.get("name") or ""), "files": []}
    for rel in _iter_project_files(root):
        raw = (root / rel).read_bytes()
        blob = encrypt_bytes(raw, code, project_id)
        out = dest / (rel + ENC_SUFFIX)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(blob)
        manifest["files"].append({"path": rel, "sha256": hashlib.sha256(raw).hexdigest(), "encrypted": True})
    (dest / SHARE_META).write_text(json.dumps({"project_id": project_id, "name": manifest["name"]}), encoding="utf-8")
    mblob = encrypt_bytes(json.dumps(manifest).encode("utf-8"), code, project_id)
    (dest / MANIFEST_NAME).write_bytes(mblob)
    return {"code": f"{code[:4]}-{code[4:]}", "pushed": len(manifest["files"]) + 2, "encrypted": True}


def _safe_dest(dest_root: Path, rel: str) -> Path:
    """Résout `dest_root/rel` en interdisant toute sortie de dest_root (zip-slip). Lève ValueError sinon."""
    target = (dest_root / rel).resolve()
    if target != dest_root.resolve() and dest_root.resolve() not in target.parents:
        raise ValueError(f"chemin dangereux dans le partage : {rel}")
    return target


def pull_share(cloud_path: str | Path, code: str, dest_root: str | Path) -> dict:
    """Récupère un projet partagé par code : <cloud_path>/shares/<CODE>/ → déchiffré dans `dest_root`.

    Le code est le mot de passe de chiffrement. Retourne {"pulled": int, "name": str, "encrypted": True}.
    Lève FileNotFoundError si le code n'existe pas, ValueError si code erroné, données corrompues ou chemin dangereux."""
    code = normalize_share_code(code)
    src = _share_dir(cloud_path, code)
    meta_path = src / SHARE_META
    if not meta_path.exists():
        raise FileNotFoundError(f"aucun partage trouvé pour le code {code[:4]}-****")
    project_id = json.loads(meta_path.read_text(encoding="utf-8"))["project_id"]
    manifest = json.loads(decrypt_bytes((src / MANIFEST_NAME).read_bytes(), code, project_id).decode("utf-8"))
    dest = Path(dest_root)
    dest.mkdir(parents=True, exist_ok=True)
    count = 0
    for entry in manifest["files"]:
        rel = entry["path"]
        out = _safe_dest(dest, rel)  # validation AVANT toute lecture/écriture (anti zip-slip)
        f = src / (rel + ENC_SUFFIX)
        if not f.exists():
            continue
        raw = decrypt_bytes(f.read_bytes(), code, project_id)
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError(f"intégrité rompue pour {rel}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(raw)
        count += 1
    return {"pulled": count, "name": manifest.get("name") or "", "encrypted": True}
