import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from cocoon.main_window import MainWindow
from cocoon.project import Project

EM_DASH = "\u2014"


def run():
    app = QApplication.instance() or QApplication(sys.argv)
    with tempfile.TemporaryDirectory() as root:
        project = Project.create(root, "Test", "fr")
        doc = project.add_document()
        project.rename(doc["id"], "Chapitre 1")

        win = MainWindow()
        win.show()
        win.open_project(root)
        assert win.project is not None

        top = win.tree.topLevelItem(0)
        win._on_tree_clicked(top, 0)
        assert win.current_doc_id == doc["id"]

        QTest.keyClicks(win.editor, "abc---def")
        text = win.editor.toPlainText()
        assert f"abc{EM_DASH}def" in text, text
        assert win.editor.word_count() == 1
        assert win.editor.char_count() == len(text)

        reloaded = Project.open(root)
        assert EM_DASH in reloaded.load_document(doc["id"])

        category = reloaded.add_wiki_category("Noms")
        note = reloaded.add_wiki_note(category["id"], "Aeliana")
        reloaded.set_wiki_note(category["id"], note["id"], "elfe")
        reloaded2 = Project.open(root)
        found = reloaded2.get_wiki_note(category["id"], note["id"])
        assert found["content"] == "elfe"

    print("smoke OK")


if __name__ == "__main__":
    run()
