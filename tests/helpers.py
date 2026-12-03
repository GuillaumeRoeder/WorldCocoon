"""Utilitaires communs aux tests offscreen : application Qt, et cr\u00e9ation d'un cocon + fen\u00eatre frais."""

import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication

from cocoon.core import storage
from cocoon.core.project import Project
from cocoon.ui.main_window import MainWindow

EM_DASH = "\u2014"


def ensure_app() -> QApplication:
    """Retourne l'instance QApplication (la cr\u00e9e si besoin)."""
    return QApplication.instance() or QApplication(sys.argv)


def fresh_window(name: str = "Test"):
    """Cr\u00e9e un cocon temporaire (2 nodes, doc n2 \u00ab Bonjour monde soulign\u00e9 \u00bb) et une MainWindow ouverte.

    Retourne (tmp, win, project, n1, n2) — garder `tmp` vivant tant que le test tourne.
    """
    ensure_app()
    tmp = tempfile.TemporaryDirectory()
    root = tmp.name
    project = Project.create(root, name, "fr")
    n1 = project.add_node(title="Chapitre 1")
    n2 = project.add_node(title="Chapitre 2")
    project.add_node(n1["id"], "Sc\u00e8ne 1.1")
    storage.write_document(root, n2["id"], "<p>Bonjour <b>monde</b> <u>soulign\u00e9</u></p>")
    win = MainWindow()
    win.show()
    assert win.open_project(root) is True
    return tmp, win, project, n1, n2
