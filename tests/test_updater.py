import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import ensure_app, fresh_window
from unittest.mock import patch


class _FakeResp:
    def __init__(self, payload):
        self._payload = payload
    def read(self):
        return json.dumps(self._payload).encode("utf-8")
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False


class _FakeRespRaw:
    def __init__(self, raw):
        self._raw = raw
    def read(self):
        return self._raw
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False


def run() -> None:
    """Tests vérification de mises à jour (backend core/updater.py + menu Fichier)."""
    from cocoon.core import updater

    # --- parsing de versions ---
    assert updater.parse_version("v1.7.4") == (1, 7, 4)
    assert updater.parse_version("1.7.10") == (1, 7, 10)
    assert updater.is_newer("v1.7.5", "1.7.4") is True
    assert updater.is_newer("v1.7.4", "1.7.4") is False
    assert updater.is_newer("v1.7.3", "1.7.4") is False

    # --- latest_release avec urlopen mocké ---
    payload = {"tag_name": "v9.9.9", "name": "Cocoon v9.9.9", "html_url": "https://example.invalid/r",
               "assets": [{"name": "Cocoon-linux-x86_64"}]}
    with patch("urllib.request.urlopen", return_value=_FakeResp(payload)):
        rel = updater.latest_release()
    assert rel["tag"] == "v9.9.9" and rel["assets"] == ["Cocoon-linux-x86_64"]
    # erreur réseau -> None n'est pas le contrat, latest_release lève : le UI attrape
    with patch("urllib.request.urlopen", side_effect=OSError("offline")):
        try:
            updater.latest_release()
            assert False
        except OSError:
            pass

    # fallback Atom si l'API GitHub échoue (rate limit / domaine bloqué)
    def _fake_urlopen(req, timeout=0):
        if "api.github.com" in req.full_url:
            raise OSError("403 rate limit")
        return _FakeRespRaw(b"<feed><entry><title>Cocoon v1.7.6</title></entry></feed>")
    with patch("urllib.request.urlopen", side_effect=_fake_urlopen):
        rel = updater.latest_release()
    assert rel["tag"] == "v1.7.6"
    with patch("urllib.request.urlopen", side_effect=OSError("offline")):
        assert updater.latest_release() is None

    # --- UI : menu Fichier -> Mettre à jour + notif si version plus récente ---
    ensure_app()
    tmp, win, project, n1, n2 = fresh_window()
    with tmp:
        from PySide6.QtWidgets import QMessageBox
        assert any(a.text() for a in win.menu_file.actions())
        assert win.action_update is not None
        with patch.object(updater, "latest_release", return_value={"tag": "v99.0.0", "name": "", "url": "https://example.invalid", "assets": []}), \
             patch.object(QMessageBox, "information") as _info:
            win.check_update_manual()
            assert not _info.called  # version dispo -> boîte non modale, pas information()
        with patch.object(updater, "latest_release", return_value={"tag": "v0.0.1", "name": "", "url": "", "assets": []}), \
             patch.object(QMessageBox, "information") as _info:
            win.check_update_manual()
            assert _info.called  # à jour -> message "dernière version"
        with patch.object(updater, "latest_release", side_effect=OSError("offline")), \
             patch.object(QMessageBox, "information") as _info:
            win.check_update_manual()
            assert _info.called  # erreur réseau -> message d'indisponibilité

    print("test_updater OK")


if __name__ == "__main__":
    run()
