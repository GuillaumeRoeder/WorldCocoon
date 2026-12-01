import os
import shutil
import sys
import tempfile
import zipfile
import xml.dom.minidom

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox

from cocoon.core import storage
from cocoon.core.exporters import export_docx, export_odt, export_pdf
from cocoon.core.manuscript import build_manuscript, iter_nodes
from cocoon.core.project import Project
from cocoon.ui.main_window import MainWindow

EM_DASH = "\u2014"


def run():
    QApplication.instance() or QApplication(sys.argv)
    with tempfile.TemporaryDirectory() as root:
        project = Project.create(root, "Test", "fr")
        assert project.get_save_mode() == "auto"
        n1 = project.add_node(title="Chapitre 1")
        n2 = project.add_node(title="Chapitre 2")
        project.add_node(n1["id"], "Scène 1.1")
        storage.write_document(root, n2["id"], "<p>Bonjour <b>monde</b> <u>souligné</u></p>")

        win = MainWindow()
        win.show()
        win.open_project(root)
        assert win.project is not None

        top = win.tree.topLevelItem(0)
        win._on_tree_clicked(top, 0)
        assert win.current_doc_id == n1["id"]

        QTest.keyClicks(win.editor, "abc---def")
        text = win.editor.toPlainText()
        assert f"abc{EM_DASH}def" in text, text
        assert win.editor.word_count() == 1
        assert win.editor.char_count() == len(text)

        with patch.object(QInputDialog, "getText", return_value=("Aeliana", True)):
            QTest.mouseClick(win.side.btn_note, Qt.MouseButton.LeftButton)
        assert win.side.wiki_tree.topLevelItemCount() == 1
        assert win.side.wiki_tree.topLevelItem(0).childCount() == 1
        with patch.object(QInputDialog, "getText", return_value=("Noms", True)):
            QTest.mouseClick(win.side.btn_category, Qt.MouseButton.LeftButton)
        assert win.side.wiki_tree.topLevelItemCount() == 2

        reloaded = Project.open(root)
        assert EM_DASH in reloaded.load_document(n1["id"])
        assert len(list(iter_nodes(reloaded.data["tree"]))) == 3
        assert len(reloaded.data["wiki"]) == 2
        default_cat = reloaded.data["wiki"][0]
        assert default_cat["title"] == "Général"
        note = default_cat["notes"][0]
        assert note["title"] == "Aeliana"
        reloaded.set_wiki_note(default_cat["id"], note["id"], "elfe")
        reloaded2 = Project.open(root)
        found = reloaded2.get_wiki_note(default_cat["id"], note["id"])
        assert found["content"] == "elfe"

        manuscript = build_manuscript(reloaded2)
        assert manuscript.blockCount() >= 4
        assert manuscript.begin().blockFormat().headingLevel() == 1
        assert manuscript.begin().text() == "Chapitre 1"

        wrap = reloaded2.wrap_in_parent([n1["id"], n2["id"]], "Partie 1")
        assert wrap is not None
        tree = reloaded2.data["tree"]
        assert [n["id"] for n in tree] == [wrap["id"]]
        assert {c["id"] for c in wrap["children"]} == {n1["id"], n2["id"]}
        reloaded3 = Project.open(root)
        assert [n["id"] for n in reloaded3.data["tree"]] == [wrap["id"]]

        exports = os.path.join(root, "exports")
        os.makedirs(exports, exist_ok=True)
        pdf_path = os.path.join(exports, "manuscrit.pdf")
        docx_path = os.path.join(exports, "manuscrit.docx")
        odt_path = os.path.join(exports, "manuscrit.odt")
        export_pdf(manuscript, pdf_path)
        export_docx(manuscript, docx_path)
        export_odt(manuscript, odt_path)

        with open(pdf_path, "rb") as fh:
            assert fh.read(5) == b"%PDF-"

        import docx

        docx_doc = docx.Document(docx_path)
        texts = [p.text for p in docx_doc.paragraphs]
        assert "Chapitre 1" in texts
        assert any("monde" in t for t in texts)
        bold_para = next(p for p in docx_doc.paragraphs if "monde" in p.text)
        assert any(r.bold for r in bold_para.runs)
        under_para = next(p for p in docx_doc.paragraphs if "souligné" in p.text)
        assert any(r.underline for r in under_para.runs)

        assert zipfile.is_zipfile(odt_path)
        with zipfile.ZipFile(odt_path) as archive:
            names = archive.namelist()
            assert "mimetype" in names and "content.xml" in names and "styles.xml" in names
            assert archive.read("mimetype").decode() == "application/vnd.oasis.opendocument.text"
            content = archive.read("content.xml").decode("utf-8")
        xml.dom.minidom.parseString(content)
        assert "Bonjour" in content
        assert 'fo:font-weight="bold"' in content
        assert "Chapitre 1" in content

        from cocoon.core.recents import load_recents

        win3 = MainWindow()
        win3.show()
        assert win3.stack.currentWidget() is win3.home
        assert win3.open_project(root) is True
        assert win3.stack.currentWidget() is win3.editor_page
        assert load_recents()[0]["path"] == root
        win3.close_project()
        assert win3.project is None
        assert win3.stack.currentWidget() is win3.home

        win6 = MainWindow()
        win6.show()
        item = win6.home.recent_list.item(0)
        assert item is not None
        win6.home.recent_list.itemClicked.emit(item)
        assert win6.project is None
        win6.home.recent_list.itemActivated.emit(item)
        assert win6.project is not None
        assert win6.stack.currentWidget() is win6.editor_page
        win6.close_project()
        assert win6.project is None

        with tempfile.TemporaryDirectory() as root4:
            p4 = Project.create(root4, "T4", "fr")
            parent = p4.add_node(title="Parent")
            p4.add_node(parent["id"], "Enfant 1")
            win4 = MainWindow()
            win4.show()
            win4.open_project(root4)
            parent_item = win4.tree.topLevelItem(0)
            parent_item.setExpanded(True)
            child = p4.add_node(parent["id"], "Enfant 2")
            win4.project = p4
            win4._reload_tree(reveal_id=child["id"])
            new_parent_item = win4.tree.topLevelItem(0)
            assert new_parent_item.isExpanded()
            assert new_parent_item.childCount() == 2
            assert win4._find_item(child["id"]) is not None
            parent_item2 = win4._find_item(parent["id"])
            parent_item2.setExpanded(False)
            win4._reload_tree()
            assert not win4._find_item(parent["id"]).isExpanded()

        from cocoon.core import backup as backup_mod

        n_backups = len(backup_mod.list_backups(root))
        entry = backup_mod.create_backup(root, "snap1")
        assert len(backup_mod.list_backups(root)) == n_backups + 1
        assert (backup_mod.backups_dir(root) / entry["id"] / "project.json").exists()
        backup_mod.override_backup(root, entry["id"], "snap1b")
        assert backup_mod.list_backups(root)[0]["label"] == "snap1b"
        backup_mod.delete_backup(root, entry["id"])
        assert len(backup_mod.list_backups(root)) == n_backups

        from PySide6.QtGui import QCloseEvent

        e3 = backup_mod.create_backup(root, "freeze1")
        p_ren = Project.open(root)
        p_ren.rename(n1["id"], "Renommé après freeze")
        assert Project.open(root).find(n1["id"])["title"] == "Renommé après freeze"

        winB = MainWindow()
        winB.show()
        assert winB.open_project(root, from_backup=True, backup_id=e3["id"]) is True
        assert winB.project.find(n1["id"])["title"] == "Chapitre 1"
        assert Project.open(root).find(n1["id"])["title"] == "Renommé après freeze"
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            winB.closeEvent(QCloseEvent())
        assert Project.open(root).find(n1["id"])["title"] == "Renommé après freeze"

        winC = MainWindow()
        winC.show()
        assert winC.open_project(root, from_backup=True, backup_id=e3["id"]) is True
        it = winC._find_item(n1["id"])
        winC._on_tree_clicked(it, 0)
        with patch.object(
            QMessageBox,
            "question",
            side_effect=[QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Yes],
        ):
            QTest.keyClicks(winC.editor, "NEW")
        assert Project.open(root).find(n1["id"])["title"] == "Chapitre 1"
        assert "NEW" in storage.read_document(root, n1["id"])
        assert (backup_mod.backups_dir(root) / e3["id"] / "project.json").exists()
        backup_mod.delete_backup(root, e3["id"])
        assert len(backup_mod.list_backups(root)) == n_backups

        win5 = MainWindow()
        win5.show()
        assert win5.open_project(root) is True
        win5._set_save_mode("manual")
        assert Project.open(root).get_save_mode() == "manual"
        top = win5.tree.topLevelItem(0)
        win5._on_tree_clicked(top, 0)
        QTest.keyClicks(win5.editor, "TEXTE_MANUEL")
        assert "TEXTE_MANUEL" not in storage.read_document(root, win5.current_doc_id)
        assert win5.dirty
        win5.save_all()
        assert "TEXTE_MANUEL" in storage.read_document(root, win5.current_doc_id)
        assert not win5.dirty
        win5._set_save_mode("auto")
        assert Project.open(root).get_save_mode() == "auto"

        e2 = backup_mod.create_backup(root, "snap2")

        win6 = MainWindow()
        win6.show()
        item = win6.home.recent_list.item(0)
        assert item is not None
        assert win6.home.recent_list.itemWidget(item) is not None
        win6.home.recent_list.itemClicked.emit(item)
        assert win6.project is None
        win6.home.recent_list.itemActivated.emit(item)
        assert win6.project is not None
        win6.close_project()

        dest = tempfile.mkdtemp()
        assert backup_mod.create_project_from_backup(root, e2["id"], dest) == dest
        assert storage.project_file(dest).exists()
        assert Project.open(dest) is not None
        shutil.rmtree(dest, ignore_errors=True)
        backup_mod.delete_backup(root, e2["id"])

        win7 = MainWindow()
        win7.show()
        assert win7.open_project(root, from_backup=True) is True
        assert win7.from_backup
        win7._on_tree_clicked(win7.tree.topLevelItem(0), 0)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            QTest.keyClicks(win7.editor, "XYZ")
        assert "XYZ" not in storage.read_document(root, win7.current_doc_id)
        assert win7.backup_save_refused
        win7.save_all()
        assert "XYZ" not in storage.read_document(root, win7.current_doc_id)

        win8 = MainWindow()
        win8.show()
        assert win8.open_project(root, from_backup=True) is True
        win8._on_tree_clicked(win8.tree.topLevelItem(0), 0)
        with patch.object(
            QMessageBox,
            "question",
            side_effect=[QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Yes],
        ):
            QTest.keyClicks(win8.editor, "ABC")
        assert "ABC" in storage.read_document(root, win8.current_doc_id)

        from PySide6.QtGui import QColor
        from PySide6.QtWidgets import QColorDialog

        from cocoon.ui.sticker_dialog import StickerDialog

        p_st = Project.open(root)
        st = p_st.add_sticker("#FF0000", "Urgent")
        p_st.set_node_sticker(n1["id"], st["id"])
        assert Project.open(root).find(n1["id"])["sticker"] == st["id"]
        win9 = MainWindow()
        win9.show()
        assert win9.open_project(root) is True
        it = win9._find_item(n1["id"])
        assert it is not None and not it.icon(0).isNull()
        with patch.object(QColorDialog, "getColor", return_value=QColor("#00FF00")), patch.object(
            QInputDialog, "getText", return_value=("Vert", True)
        ):
            dlg = StickerDialog(Project.open(root))
            dlg._on_add()
        assert any(s["color"] == "#00ff00" for s in Project.open(root).list_stickers())
        Project.open(root).remove_sticker(st["id"])
        reloaded_st = Project.open(root)
        assert reloaded_st.find(n1["id"]).get("sticker") is None
        assert all(s["id"] != st["id"] for s in reloaded_st.list_stickers())

    print("smoke OK")


if __name__ == "__main__":
    run()
