"""Tests du noyau de synchro cloud (cocoon/core/cloud.py) : conteneur chiffré, push/pull, détection des modifs locales."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cocoon.core import cloud, storage
from cocoon.core.project import Project

PASSWORD = "mot-de-passe-secret"


def make_project(root: str, name: str = "Roman") -> tuple:
    """Crée un cocon minimal avec un document ; retourne (project, node)."""
    project = Project.create(root, name, "fr")
    n1 = project.add_node(title="Chapitre 1")
    storage.write_document(root, n1["id"], "<p>Il était une fois</p>")
    return project, n1


def test_push_creates_single_encrypted_container() -> None:
    """Push = un seul fichier <cloud_id>.cocon.enc (le nom du projet n'apparaît pas), en-tête lisible sans mot de passe."""
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "cocon")
        cloud_dir = os.path.join(tmp, "cloud")
        project, _n = make_project(root)
        cloud.set_cloud_config(project.data, cloud_dir, PASSWORD)
        result = cloud.push_project(root, project.data)
        assert result["file"].endswith(cloud.ENC_SUFFIX)
        assert "Roman" not in result["file"]
        path = cloud.container_path(cloud.get_cloud_config(project.data))
        assert path.exists()
        header = cloud.read_header(path.read_bytes())
        assert header["project_id"] == project.data["cloud"]["cloud_id"]
        assert len(header["sha256"]) == 64
        # le contenu en clair du projet n'est pas présent dans le conteneur
        assert b"Il \xc3\xa9tait une fois" not in path.read_bytes()


def test_push_pull_roundtrip_between_two_machines() -> None:
    """Push depuis la machine A, Pull depuis la machine B (même config cloud) : contenu identique."""
    with tempfile.TemporaryDirectory() as tmp:
        root_a = os.path.join(tmp, "a")
        root_b = os.path.join(tmp, "b")
        cloud_dir = os.path.join(tmp, "cloud")
        pa, _na = make_project(root_a)
        cloud.set_cloud_config(pa.data, cloud_dir, PASSWORD)
        cloud.push_project(root_a, pa.data)
        # machine B : cocon vide + même id cloud
        pb, _nb = make_project(root_b, "Roman copie")
        cfg_a = cloud.get_cloud_config(pa.data)
        cloud.set_cloud_config(pb.data, cloud_dir, PASSWORD)
        pb.data["cloud"]["cloud_id"] = cfg_a["cloud_id"]
        result = cloud.pull_project(root_b, pb.data)
        assert result["status"] == "ok"
        assert storage.read_document(root_b, _na["id"]) == "<p>Il était une fois</p>"
        st = cloud.cloud_status(root_b, pb.data)
        assert st["configured"] and st["remote"] and not st["local_modified"] and not st["remote_newer"]


def test_wrong_password_rejected() -> None:
    """Un mauvais mot de passe lève ValueError (et ne touche pas au disque)."""
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "cocon")
        cloud_dir = os.path.join(tmp, "cloud")
        project, _n = make_project(root)
        cloud.set_cloud_config(project.data, cloud_dir, PASSWORD)
        cloud.push_project(root, project.data)
        cloud.set_cloud_password(project.data, "mauvais")
        try:
            cloud.pull_project(root, project.data, force=True)
            raise AssertionError("ValueError attendu")
        except ValueError:
            pass


def test_local_modified_blocks_pull_then_force_backs_up() -> None:
    """Pull bloqué si modifs locales non pushées ; force=True archive le local dans backups/ puis écrase."""
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "cocon")
        cloud_dir = os.path.join(tmp, "cloud")
        project, _n = make_project(root)
        cloud.set_cloud_config(project.data, cloud_dir, PASSWORD)
        cloud.push_project(root, project.data)
        storage.write_document(root, _n["id"], "<p>modifié localement</p>")
        st = cloud.cloud_status(root, project.data)
        assert st["local_modified"]
        assert cloud.pull_project(root, project.data)["status"] == "local_modified"
        result = cloud.pull_project(root, project.data, force=True)
        assert result["status"] == "ok" and result["backup"]
        assert os.path.exists(result["backup"])
        assert storage.read_document(root, _n["id"]) == "<p>Il était une fois</p>"


def test_password_change_reencrypts_on_next_push() -> None:
    """Changer le mot de passe dans la config rechiffre au prochain Push : l'ancien mot de passe ne marche plus."""
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "cocon")
        cloud_dir = os.path.join(tmp, "cloud")
        project, _n = make_project(root)
        cloud.set_cloud_config(project.data, cloud_dir, PASSWORD)
        cloud.push_project(root, project.data)
        cloud.set_cloud_password(project.data, "nouveau-mdp")
        cloud.push_project(root, project.data)
        blob = cloud.container_path(cloud.get_cloud_config(project.data)).read_bytes()
        try:
            cloud.decrypt_container(blob, PASSWORD)
            raise AssertionError("ValueError attendu avec l'ancien mot de passe")
        except ValueError:
            pass
        payload, _ = cloud.decrypt_container(blob, "nouveau-mdp")
        import io, zipfile
        with zipfile.ZipFile(io.BytesIO(payload)) as zf:
            docs = [n for n in zf.namelist() if n.startswith("documents/")]
            assert any(b"fois" in zf.read(n) for n in docs)


def run() -> None:
    """Lance tous les tests cloud."""
    test_push_creates_single_encrypted_container()
    test_push_pull_roundtrip_between_two_machines()
    test_wrong_password_rejected()
    test_local_modified_blocks_pull_then_force_backs_up()
    test_password_change_reencrypts_on_next_push()
    print("cloud OK")


if __name__ == "__main__":
    run()
