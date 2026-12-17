"""Synchro cloud d'un cocon (v3) : un seul conteneur chiffré par projet, déposé dans un dossier
local synchronisé par le fournisseur de l'utilisateur (Proton Drive, Google Drive, Dropbox…).

Principes retenus :
- chiffrement de bout en bout par mot de passe de projet (AES-256-GCM, clé dérivée par
  PBKDF2-HMAC-SHA256) : le cloud ne voit qu'un fichier illisible ;
- en-tête en clair minimal (id aléatoire, timestamp, empreinte) pour comparer les versions
  sans déchiffrer — le nom du projet n'apparaît nulle part côté cloud ;
- Push/Pull explicites ; le Pull refuse d'écraser des modifications locales non pushées
  (sauf `force=True`, auquel cas le local est d'abord archivé dans `backups/`) ;
- le mot de passe est stocké en clair dans `project.json` (`cloud.password`) : la protection
  vise le cloud, pas la machine locale.

Backend pur (aucun widget Qt), testable hors UI.
"""

import hashlib
import io
import json
import secrets
import struct
import time
import uuid
import zipfile
from pathlib import Path

CLOUD_KEY = "cloud"  # clé dans project.json : {"path", "password", "cloud_id", "last_sync"}
ENC_SUFFIX = ".cocon.enc"
MAGIC = b"COC2"

_KDF_ITERATIONS = 600_000
_SALT_SIZE = 16
_NONCE_SIZE = 12


def get_cloud_config(data: dict) -> dict | None:
    """Retourne la config cloud du projet {path, password, cloud_id, last_sync}, ou None si non configurée."""
    cfg = data.get(CLOUD_KEY)
    if not cfg or not cfg.get("path"):
        return None
    return cfg


def get_cloud_id(data: dict) -> str:
    """Retourne l'id cloud du projet (créé et persisté dans la config si absent)."""
    cfg = data.get(CLOUD_KEY)
    if cfg is None:
        cfg = {"path": "", "password": "", "cloud_id": "", "last_sync": {}}
        data[CLOUD_KEY] = cfg
    if not cfg.get("cloud_id"):
        cfg["cloud_id"] = uuid.uuid4().hex
    return cfg["cloud_id"]


def set_cloud_config(data: dict, path: str, password: str = "") -> dict:
    """Définit le dossier cloud du projet (et le mot de passe) ; crée l'id cloud si absent. Retourne la config."""
    cfg = data.get(CLOUD_KEY) or {}
    cfg["path"] = str(path)
    cfg["password"] = password or ""
    cfg.setdefault("last_sync", {})
    data[CLOUD_KEY] = cfg
    get_cloud_id(data)
    return cfg


def set_cloud_password(data: dict, password: str) -> None:
    """Change le mot de passe stocké (le conteneur est rechiffré au prochain Push)."""
    cfg = data.get(CLOUD_KEY)
    if cfg is None:
        return
    cfg["password"] = password or ""


def container_path(cfg: dict) -> Path:
    """Chemin du conteneur cloud : <path>/<cloud_id>.cocon.enc (l'id isole les homonymes, le nom du projet n'apparaît pas)."""
    return Path(cfg["path"]) / f"{cfg['cloud_id']}{ENC_SUFFIX}"


def _derive_key(password: str, salt: bytes) -> bytes:
    """Dérive une clé AES-256 depuis le mot de passe et le sel (PBKDF2-HMAC-SHA256)."""
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _KDF_ITERATIONS, dklen=32)


def _iter_project_files(root: Path) -> list:
    """Liste les fichiers du cocon à embarquer (relatifs à la racine, triés, `backups/` exclu)."""
    files = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and "backups" not in p.relative_to(root).parts:
            files.append(p)
    return files


def content_hash(root: str | Path) -> str:
    """Empreinte SHA-256 du contenu du cocon (chemins relatifs + contenu des fichiers) pour détecter les modifications locales."""
    root = Path(root)
    h = hashlib.sha256()
    for p in _iter_project_files(root):
        h.update(p.relative_to(root).as_posix().encode("utf-8"))
        h.update(p.read_bytes())
    return h.hexdigest()


def _zip_project(root: str | Path) -> bytes:
    """Sérialise le cocon (hors `backups/`) dans un ZIP en mémoire."""
    root = Path(root)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in _iter_project_files(root):
            zf.write(p, p.relative_to(root).as_posix())
    return buf.getvalue()


def _unzip_project(root: str | Path, blob: bytes) -> None:
    """Extrait un ZIP de cocon dans `root` (écrase les fichiers existants, crée les dossiers)."""
    root = Path(root)
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        zf.extractall(root)


def encrypt_container(payload: bytes, password: str, project_id: str, timestamp: float | None = None) -> bytes:
    """Chiffre `payload` (AES-256-GCM) et préfixe un en-tête clair JSON.

    Format : b"COC2" + u32be(len(header)) + header_json + sel(16) + nonce(12) + ciphertext+tag.
    L'en-tête clair contient {project_id, timestamp, sha256} (empreinte du payload chiffré).
    """
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    ts = time.time() if timestamp is None else timestamp
    salt = secrets.token_bytes(_SALT_SIZE)
    nonce = secrets.token_bytes(_NONCE_SIZE)
    key = _derive_key(password, salt)
    ct = AESGCM(key).encrypt(nonce, payload, None)
    body = salt + nonce + ct
    header = json.dumps({
        "project_id": project_id,
        "timestamp": ts,
        "sha256": hashlib.sha256(body).hexdigest(),
    }, ensure_ascii=False).encode("utf-8")
    return MAGIC + struct.pack(">I", len(header)) + header + body


def read_header(blob: bytes) -> dict:
    """Lit l'en-tête clair d'un conteneur (sans déchiffrer). Lève ValueError si le format est inconnu."""
    if not blob.startswith(MAGIC):
        raise ValueError("format de conteneur inconnu")
    (hlen,) = struct.unpack(">I", blob[4:8])
    return json.loads(blob[8:8 + hlen].decode("utf-8"))


def decrypt_container(blob: bytes, password: str) -> tuple:
    """Déchiffre un conteneur ; retourne (payload, header). Lève ValueError si mot de passe erroné ou données corrompues."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    header = read_header(blob)
    (hlen,) = struct.unpack(">I", blob[4:8])
    body = blob[8 + hlen:]
    salt = body[:_SALT_SIZE]
    nonce = body[_SALT_SIZE:_SALT_SIZE + _NONCE_SIZE]
    ct = body[_SALT_SIZE + _NONCE_SIZE:]
    key = _derive_key(password, salt)
    try:
        payload = AESGCM(key).decrypt(nonce, ct, None)
    except Exception:
        raise ValueError("mot de passe erroné ou données corrompues")
    return payload, header


def _last_sync(data: dict) -> dict:
    cfg = data.get(CLOUD_KEY) or {}
    return cfg.get("last_sync") or {}


def cloud_status(root: str | Path, data: dict) -> dict:
    """État de synchro pour l'UI : {configured, remote, remote_newer, local_modified}."""
    cfg = get_cloud_config(data)
    if cfg is None:
        return {"configured": False, "remote": False, "remote_newer": False, "local_modified": False}
    remote = container_path(cfg).exists()
    remote_newer = False
    if remote:
        try:
            header = read_header(container_path(cfg).read_bytes())
            remote_newer = header.get("timestamp", 0) > (_last_sync(data).get("timestamp") or 0)
        except ValueError:
            remote_newer = True
    local_modified = content_hash(root) != (_last_sync(data).get("local_hash") or "")
    return {"configured": True, "remote": remote, "remote_newer": remote_newer, "local_modified": local_modified}


def push_project(root: str | Path, data: dict) -> dict:
    """Pousse le cocon vers le dossier cloud configuré sous forme d'un conteneur chiffré.

    Retourne {"file", "timestamp", "sha256", "cloud_newer_before"}. Lève ValueError si le cloud
    n'est pas configuré ou si le mot de passe est vide.
    """
    cfg = get_cloud_config(data)
    if cfg is None:
        raise ValueError("cloud non configuré pour ce projet")
    password = cfg.get("password") or ""
    if not password:
        raise ValueError("mot de passe requis")
    root = Path(root)
    dest = container_path(cfg)
    cloud_newer_before = False
    if dest.exists():
        try:
            header = read_header(dest.read_bytes())
            cloud_newer_before = header.get("timestamp", 0) > (_last_sync(data).get("timestamp") or 0)
        except ValueError:
            cloud_newer_before = True
    ts = time.time()
    blob = encrypt_container(_zip_project(root), password, cfg["cloud_id"], timestamp=ts)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_bytes(blob)
    tmp.replace(dest)
    cfg["last_sync"] = {"timestamp": ts, "sha256": read_header(blob)["sha256"], "local_hash": content_hash(root)}
    return {"file": dest.name, "timestamp": ts, "sha256": cfg["last_sync"]["sha256"], "cloud_newer_before": cloud_newer_before}


def _backup_local(root: Path) -> Path:
    """Archive le cocon local dans `backups/cloud-pull-<ts>.zip` avant un Pull forcé."""
    backups = root / "backups"
    backups.mkdir(parents=True, exist_ok=True)
    dest = backups / f"cloud-pull-{int(time.time())}.zip"
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in _iter_project_files(root):
            zf.write(p, p.relative_to(root).as_posix())
    return dest


def pull_project(root: str | Path, data: dict, force: bool = False) -> dict:
    """Récupère le conteneur cloud et l'extrait dans le cocon local.

    Retourne {"status": "ok" | "local_modified" | "not_found", ...}. Si le local a des modifications
    non pushées et `force=False`, rien n'est touché et le statut "local_modified" est retourné ;
    avec `force=True` le local est d'abord archivé dans `backups/`. Lève ValueError si le mot de
    passe est erroné ou si le cloud n'est pas configuré.
    """
    cfg = get_cloud_config(data)
    if cfg is None:
        raise ValueError("cloud non configuré pour ce projet")
    root = Path(root)
    dest = container_path(cfg)
    if not dest.exists():
        return {"status": "not_found"}
    last_hash = _last_sync(data).get("local_hash") or ""
    if last_hash and content_hash(root) != last_hash:
        if not force:
            return {"status": "local_modified"}
        backup_path = _backup_local(root)
    else:
        # jamais synchronisé sur cette machine (last_sync vide) : on archive quand même le local par sécurité
        backup_path = _backup_local(root) if last_hash == "" else None
    password = cfg.get("password") or ""
    if not password:
        raise ValueError("mot de passe requis")
    payload, header = decrypt_container(dest.read_bytes(), password)
    _unzip_project(root, payload)
    cfg["last_sync"] = {"timestamp": header["timestamp"], "sha256": header["sha256"], "local_hash": content_hash(root)}
    return {"status": "ok", "backup": str(backup_path) if backup_path else None, "timestamp": header["timestamp"]}
