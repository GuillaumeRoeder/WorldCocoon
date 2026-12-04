import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import ensure_app, fresh_window
from unittest.mock import patch
from PySide6.QtWidgets import QMessageBox


def run() -> None:
    """Tests synchro cloud (backend core/cloud.py + menu Cloud)."""
    from cocoon.core import cloud as cloud_core

    # --- backend : config + id unique + chiffrement round-trip ---
    tmp2 = __import__("tempfile").TemporaryDirectory()
    root = os.path.join(tmp2.name, "cocon")
    os.makedirs(os.path.join(root, "documents"))
    with open(os.path.join(root, "project.json"), "w") as f:
        f.write('{"name": "Test"}')
    with open(os.path.join(root, "documents", "a.html"), "w") as f:
        f.write("<p>bonjour</p>")
    data = {"name": "Test"}
    cfg = cloud_core.set_cloud_config(data, "local", os.path.join(tmp2.name, "cloud"), "secret123")
    assert data["cloud_id"] and cloud_core.get_cloud_id(data) == data["cloud_id"]
    assert cloud_core.get_cloud_config(data)["code"] == "secret123"
    blob = cloud_core.encrypt_bytes(b"hello", "secret123", data["cloud_id"])
    assert blob and blob.startswith(b"COC1")
    assert cloud_core.decrypt_bytes(blob, "secret123", data["cloud_id"]) == b"hello"
    try:
        cloud_core.decrypt_bytes(blob, "mauvais", data["cloud_id"])
        assert False
    except ValueError:
        pass
    assert cloud_core.encrypt_bytes(b"x", "", "id") is None

    # push chiffré : le cloud ne contient aucun fichier en clair
    r = cloud_core.push_project(root, data)
    assert r["pushed"] == 3 and r["encrypted"] is True
    cloud_dir = cloud_core.cloud_project_dir(cfg, data["cloud_id"])
    assert os.path.exists(os.path.join(cloud_dir, "manifest.json.enc"))
    assert not os.path.exists(os.path.join(cloud_dir, "project.json"))
    # pull chiffré dans un dossier neuf
    r2 = cloud_core.pull_project(root, data, dest_root=os.path.join(tmp2.name, "restore"))
    assert r2["pulled"] == 2 and r2["encrypted"] is True
    with open(os.path.join(tmp2.name, "restore", "documents", "a.html")) as f:
        assert f.read() == "<p>bonjour</p>"
    # push en clair si pas de code
    data2 = {"name": "T2"}
    cloud_core.set_cloud_config(data2, "local", os.path.join(tmp2.name, "cloud2"), "")
    assert cloud_core.push_project(root, data2)["encrypted"] is False
    # pull sans manifest cloud
    data3 = {"name": "X"}
    cloud_core.set_cloud_config(data3, "local", os.path.join(tmp2.name, "vide"), "")
    try:
        cloud_core.pull_project(root, data3)
        assert False
    except FileNotFoundError:
        pass
    tmp2.cleanup()

    # --- UI : menu Cloud grisé sans config, actif après config ---
    ensure_app()
    tmp, win, project, n1, n2 = fresh_window()
    with tmp:
        assert win.action_cloud_push.isEnabled() is False
        assert win.action_cloud_pull.isEnabled() is False
        assert win.action_cloud_config.isEnabled() is True
        # config via le dialogue (champs remplis directement, pas de exec modal)
        from cocoon.ui.cloud_dialog import CloudDialog
        dlg = CloudDialog(win.project, win)
        dlg.path_edit.setText(os.path.join(tmp.name, "cloud"))
        dlg.code_edit.setText("code42")
        dlg._save()
        assert cloud_core.get_cloud_config(win.project.data) is not None
        assert win.action_cloud_push.isEnabled() is True
        assert win.action_cloud_pull.isEnabled() is True
        # push réel vers le dossier cloud
        win.cloud_push()
        cfg = cloud_core.get_cloud_config(win.project.data)
        assert os.path.exists(os.path.join(cloud_core.cloud_project_dir(cfg, win.project.data["cloud_id"]), "manifest.json.enc"))
        # pull : backup proposé (Oui) puis récupération
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            win.cloud_pull()
        from cocoon.core.backup import list_backups
        assert any("pull" in (b.get("label") or "") for b in list_backups(win.project.root))
        # sans projet ouvert : grisé
        win.close_project()
        assert win.action_cloud_push.isEnabled() is False
        assert win.action_cloud_pull.isEnabled() is False

    print("test_cloud OK")


if __name__ == "__main__":
    run()
