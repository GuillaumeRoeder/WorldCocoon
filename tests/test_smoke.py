import os
import shutil
import sys
import tempfile
import zipfile
import xml.dom.minidom

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unittest.mock import patch

from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog, QLabel, QMessageBox, QToolButton

from cocoon.core import storage
from cocoon.core.exporters import export_docx, export_odt, export_pdf
from cocoon.core.i18n import tr
from cocoon.core.manuscript import build_manuscript, iter_nodes
from cocoon.core.project import Project
from cocoon.ui.main_window import MainWindow
from cocoon.ui.tree_widget import ROLE_ID, ROLE_TYPE

EM_DASH = "\u2014"


def run() -> None:
    """Test de bout en bout offscreen : projet, nodes, wiki (rich text), backups, sauvegardes, exports, et features v1
    (stats + historique, chaleur, renommage, thèmes, focus, barre de formatage, sons, dialogue de stats)."""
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

        root_item = win.tree.topLevelItem(0)
        assert root_item.text(0) == "Livre"
        assert win.project.is_root(root_item.data(0, ROLE_ID))
        assert win.tree.topLevelItem(1).data(0, ROLE_TYPE) == "trash"
        top = root_item.child(0)
        win._on_tree_clicked(top, 0)
        assert win.current_doc_id == n1["id"]

        QTest.keyClicks(win.editor, "abc---def")
        text = win.editor.toPlainText()
        assert f"abc{EM_DASH}def" in text, text
        assert win.editor.word_count() == 1
        assert win.editor.char_count() == len(text)

        from PySide6.QtGui import QTextCursor as _QTC2
        win.editor.setPlainText(f"{EM_DASH} Bonjour.")
        _cur = win.editor.textCursor()
        _cur.movePosition(_QTC2.MoveOperation.End)
        win.editor.setTextCursor(_cur)
        QTest.keyClick(win.editor, Qt.Key.Key_Return)
        assert win.editor.toPlainText() == f"{EM_DASH} Bonjour.\n\t{EM_DASH} "
        win.editor.setPlainText("Texte normal.")
        _cur = win.editor.textCursor()
        _cur.movePosition(_QTC2.MoveOperation.End)
        win.editor.setTextCursor(_cur)
        QTest.keyClick(win.editor, Qt.Key.Key_Return)
        assert win.editor.toPlainText() == "Texte normal.\n\t"
        win.editor.setPlainText(f"abc{EM_DASH}def")

        w1 = win.project.add_wikinode(title="Noms")
        w2 = win.project.add_wikinode(w1["id"], "Aeliana")
        win.project.set_wikinode_content(w2["id"], "elfe")
        win._reload_wiki(reveal_id=w2["id"])
        assert win.side.wiki_tree.topLevelItemCount() == 2
        wiki_root_item = win.side.wiki_tree.topLevelItem(0)
        assert wiki_root_item.text(0) == "Wiki"
        assert wiki_root_item.childCount() == 1
        win._on_wiki_clicked(wiki_root_item.child(0).child(0), 0)
        assert win.current_wiki == w2["id"]
        assert win.side.wiki_edit.toPlainText() == "elfe"
        from PySide6.QtGui import QTextCursor as _QTC

        win.side.wiki_edit.moveCursor(_QTC.MoveOperation.End)
        QTest.keyClicks(win.side.wiki_edit, "!")
        w_content = win.project.get_wikinode(w2["id"])["content"]
        from cocoon.core.stats import html_to_text

        assert html_to_text(w_content) == "elfe!"

        reloaded = Project.open(root)
        assert EM_DASH in reloaded.load_document(n1["id"])
        assert len(list(iter_nodes(reloaded.data["tree"]))) == 4
        assert len(reloaded.data["wiki"]) == 1
        w_root = reloaded.data["wiki"][0]
        assert w_root["title"] == "Wiki" and w_root.get("root")
        assert w_root["children"][0]["title"] == "Noms"
        assert w_root["children"][0]["children"][0]["title"] == "Aeliana"
        assert html_to_text(w_root["children"][0]["children"][0]["content"]) == "elfe!"
        reloaded2 = Project.open(root)

        tmp = win.project.add_node(title="Temporaire")
        win._reload_tree()
        assert win.tree.topLevelItemCount() == 2
        win.project.move_to_trash(tmp["id"])
        win._reload_tree()
        assert win.tree.topLevelItemCount() == 2
        trash_item = win.tree.topLevelItem(1)
        assert trash_item.data(0, ROLE_TYPE) == "trash"
        assert trash_item.childCount() == 1
        assert win.tree.is_in_trash(trash_item.child(0))
        win._on_tree_clicked(trash_item.child(0), 0)
        assert win.current_doc_id == n1["id"]
        tmp2 = win.project.add_node(title="Temp2")
        win.project.move_to_trash(tmp2["id"])
        assert win.project.find(tmp2["id"]) is None
        assert len(win.project.data["trash"]) == 2
        win.project.empty_trash()
        win._reload_tree()
        assert win.tree.topLevelItemCount() == 2
        assert win.tree.topLevelItem(0).data(0, ROLE_TYPE) != "trash"
        assert win.tree.topLevelItem(1).data(0, ROLE_TYPE) == "trash"
        assert win.tree.topLevelItem(1).childCount() == 0

        win.project.move_wikinode_to_trash(w2["id"])
        win._reload_wiki()
        assert win.side.wiki_tree.topLevelItemCount() == 2
        wtrash = win.side.wiki_tree.topLevelItem(1)
        assert wtrash.data(0, ROLE_TYPE) == "trash"
        assert wtrash.childCount() == 1
        w3 = win.project.add_wikinode(title="Supp")
        win.project.move_wikinode_to_trash(w3["id"])
        assert win.project.get_wikinode(w3["id"]) is None
        assert len(win.project.data["wiki_trash"]) == 2
        win.project.empty_wiki_trash()
        win._reload_wiki()
        assert win.side.wiki_tree.topLevelItemCount() == 2

        import copy as _copy
        root_id = win.project.root_node()["id"]
        assert win.project.move_to_trash(root_id) is None
        assert win.project.root_node()["id"] == root_id
        stR = win.project.add_sticker("#ABCDEF", "R")
        win.project.set_node_sticker(root_id, stR["id"])
        assert win.project.find(root_id).get("sticker") is None
        win.project.remove_sticker(stR["id"])
        assert win.project.wrap_in_parent([root_id, n1["id"]], "Nope") is None
        assert win.project.root_node()["id"] == root_id
        orphan = win.project.add_node(title="Orphelin")
        assert win.project.node_path(orphan["id"])[0] == "Livre"
        fake = {"id": "x", "type": "node", "title": "X", "sticker": None, "children": []}
        tree_s, trash_s = win.project.sanitize_tree([fake, _copy.deepcopy(win.project.root_node())])
        assert len(tree_s) == 1 and tree_s[0]["id"] == root_id and trash_s == []
        assert any(c["id"] == "x" for c in tree_s[0]["children"])
        fake_trash = {"id": "t", "type": "trash", "title": "t", "children": [{"id": "z", "type": "node", "title": "Z", "children": []}]}
        tree_s2, trash_s2 = win.project.sanitize_tree([fake_trash, _copy.deepcopy(win.project.root_node())])
        assert len(tree_s2) == 1 and trash_s2 and trash_s2[0]["id"] == "z"
        wroot = win.project.wiki_root_node()
        assert wroot is not None and wroot["title"] == "Wiki"
        assert win.project.move_wikinode_to_trash(wroot["id"]) is None
        assert win.project.wiki_root_node()["id"] == wroot["id"]
        wnew = win.project.add_wikinode(title="PageTest")
        assert wroot["children"][-1]["id"] == wnew["id"]

        nodes_before = len(list(iter_nodes(win.project.data["tree"])))
        wiki_before = (len(win.project.data["wiki"]), len(win.project.data["wiki_trash"]))
        for bad in ("", "   ", "\t\n "):
            with patch.object(QInputDialog, "getText", return_value=(bad, True)):
                win._ask_add_node(None)
                win._ask_add_wikinode(None)
        with patch.object(QInputDialog, "getText", return_value=("Annulé", False)):
            win._ask_add_node(None)
            win._ask_add_wikinode(None)
        assert len(list(iter_nodes(win.project.data["tree"]))) == nodes_before
        assert (len(win.project.data["wiki"]), len(win.project.data["wiki_trash"])) == wiki_before

        assert win.project.add_node(title="") is None
        assert win.project.add_node(title="   ") is None
        assert win.project.add_wikinode(title="") is None
        assert win.project.add_wikinode(title=" \t ") is None
        assert win.project.wrap_in_parent([n1["id"]], "") is None
        win.project.rename(n1["id"], "   ")
        assert win.project.find(n1["id"])["title"] == "Chapitre 1"
        win.project.rename_wikinode(w1["id"], "")
        assert win.project.get_wikinode(w1["id"])["title"] == "Noms"

        with tempfile.TemporaryDirectory() as rootN:
            winN = MainWindow()
            winN.show()
            with patch.object(QFileDialog, "getExistingDirectory", return_value=""):
                winN.new_project()
            assert winN.project is None
            with patch.object(QFileDialog, "getExistingDirectory", return_value=rootN), patch.object(
                QInputDialog, "getText", return_value=("", True)
            ):
                winN.new_project()
            assert winN.project is None
            with patch.object(QFileDialog, "getExistingDirectory", return_value=rootN), patch.object(
                QInputDialog, "getText", return_value=("ProjetDef", True)
            ):
                winN.new_project()
            assert winN.project is not None
            proj_folder = os.path.join(rootN, "ProjetDef")
            assert os.path.normpath(str(winN.project.root)) == os.path.normpath(proj_folder)
            assert storage.project_file(proj_folder).exists()
            new_tree = winN.project.data["tree"]
            assert len(new_tree) == 1
            assert new_tree[0]["title"] == "Livre" and new_tree[0].get("root")
            assert new_tree[0]["children"][0]["title"] == tr("default_node")
            assert winN.tree.topLevelItemCount() == 2
            assert winN.tree.topLevelItem(0).data(0, ROLE_ID) == new_tree[0]["id"]
            assert winN.tree.topLevelItem(0).child(0).data(0, ROLE_ID) == new_tree[0]["children"][0]["id"]
            assert storage.read_document(proj_folder, new_tree[0]["children"][0]["id"]) == ""
            winN.close_project()
            assert winN.project is None
            with patch.object(QFileDialog, "getExistingDirectory", return_value=rootN), patch.object(
                QInputDialog, "getText", return_value=("ProjetDef", True)
            ), patch.object(QMessageBox, "warning") as warn_exists:
                winN.new_project()
            assert winN.project is None
            assert warn_exists.called
            with patch.object(QFileDialog, "getExistingDirectory", return_value=rootN), patch.object(
                QInputDialog, "getText", return_value=("Mon/Projet:*Test", True)
            ):
                winN.new_project()
            assert winN.project is not None
            assert os.path.normpath(str(winN.project.root)) == os.path.normpath(os.path.join(rootN, "Mon_Projet__Test"))
            assert winN.project.data["name"] == "Mon/Projet:*Test"
            winN.close_project()
            assert winN.project is None

        manuscript = build_manuscript(reloaded2)
        assert manuscript.blockCount() >= 4
        assert manuscript.begin().blockFormat().headingLevel() == 1
        assert manuscript.begin().text() == "Livre"

        wrap = reloaded2.wrap_in_parent([n1["id"], n2["id"]], "Partie 1")
        assert wrap is not None
        tree = reloaded2.data["tree"]
        assert [n["id"] for n in tree] == [reloaded2.root_node()["id"]]
        assert [c["id"] for c in tree[0]["children"]] == [wrap["id"]]
        assert {c["id"] for c in wrap["children"]} == {n1["id"], n2["id"]}
        reloaded3 = Project.open(root)
        assert [n["id"] for n in reloaded3.data["tree"]] == [reloaded3.root_node()["id"]]
        assert [c["id"] for c in reloaded3.data["tree"][0]["children"]] == [wrap["id"]]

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

        winH = MainWindow()
        winH.show()
        assert winH.menuBar().cornerWidget(Qt.Corner.TopLeftCorner) is winH.btn_home
        from cocoon.ui.icons import LOGO_PATH, logo_icon

        assert LOGO_PATH.exists()
        assert not logo_icon(32).pixmap(32, 32).isNull()
        assert not winH.btn_home.icon().isNull()
        assert not winH.windowIcon().isNull()
        row_widget = None
        for i in range(winH.home.recent_list.count()):
            it = winH.home.recent_list.item(i)
            w = winH.home.recent_list.itemWidget(it)
            if w is not None and w.property("recent_path") == root:
                row_widget = w
        assert row_widget is not None
        btn_backups = row_widget.findChild(QToolButton)
        assert btn_backups is not None and not btn_backups.isEnabled()
        assert any(lbl.text() == tr("backups") for lbl in row_widget.findChildren(QLabel))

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
            parent_item = win4._find_item(parent["id"])
            parent_item.setExpanded(True)
            child = p4.add_node(parent["id"], "Enfant 2")
            win4.project = p4
            win4._reload_tree(reveal_id=child["id"])
            new_parent_item = win4._find_item(parent["id"])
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

        winG = MainWindow()
        winG.show()
        assert winG.open_project(root) is True
        winG._set_save_mode("manual")
        winG._on_tree_clicked(winG.tree.topLevelItem(0), 0)
        gid = winG.current_doc_id
        QTest.keyClicks(winG.editor, "ZZZ")
        assert winG.dirty
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel):
            winG._go_home()
        assert winG.project is not None
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Discard):
            winG._go_home()
        assert winG.project is None
        assert winG.stack.currentWidget() is winG.home
        assert "ZZZ" not in storage.read_document(root, gid)
        QSettings("WorldCocoon", "Cocoon").setValue("save_mode", "auto")
        Project.open(root).set_save_mode("auto")

        eb = backup_mod.create_backup(root, "gohome")
        winGB = MainWindow()
        winGB.show()
        assert winGB.open_project(root, from_backup=True, backup_id=eb["id"]) is True
        with patch.object(
            QMessageBox, "question", side_effect=[QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Yes]
        ) as q_yes:
            winGB._go_home()
        assert q_yes.call_count == 2
        assert winGB.project is None
        winGB2 = MainWindow()
        winGB2.show()
        assert winGB2.open_project(root, from_backup=True, backup_id=eb["id"]) is True
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No) as q_no:
            winGB2._go_home()
        assert q_no.call_count == 1
        assert winGB2.project is not None
        winGB2._go_home()
        assert winGB2.project is None
        backup_mod.delete_backup(root, eb["id"])

        e2 = backup_mod.create_backup(root, "snap2")

        winH2 = MainWindow()
        winH2.show()
        row2 = None
        for i in range(winH2.home.recent_list.count()):
            it = winH2.home.recent_list.item(i)
            w = winH2.home.recent_list.itemWidget(it)
            if w is not None and w.property("recent_path") == root:
                row2 = w
        assert row2 is not None and row2.findChild(QToolButton).isEnabled()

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
        dlg_edit = StickerDialog(Project.open(root))
        with patch.object(QColorDialog, "getColor", return_value=QColor("#0000FF")):
            dlg_edit._change_color(st["id"])
        assert next(s for s in Project.open(root).list_stickers() if s["id"] == st["id"])["color"] == "#0000ff"
        with patch.object(QInputDialog, "getText", return_value=("Urgent v2", True)):
            dlg_edit._rename_sticker(st["id"])
        edited = next(s for s in Project.open(root).list_stickers() if s["id"] == st["id"])
        assert edited["label"] == "Urgent v2" and edited["color"] == "#0000ff"
        assert Project.open(root).find(n1["id"])["sticker"] == st["id"]
        assert dlg_edit.list.count() == 2 and not dlg_edit.list.item(0).icon().isNull()
        Project.open(root).remove_sticker(st["id"])
        reloaded_st = Project.open(root)
        assert reloaded_st.find(n1["id"]).get("sticker") is None
        assert all(s["id"] != st["id"] for s in reloaded_st.list_stickers())

        from cocoon.core.recents import load_recents as _load_recents

        rootD = tempfile.mkdtemp()
        try:
            pD = Project.create(rootD, "ASupprimer", "fr")
            pD.add_node(title="x")
            winD = MainWindow()
            winD.show()
            assert winD.open_project(rootD) is True
            winD.close_project()
            assert storage.project_file(rootD).exists()
            assert any(r["path"] == rootD for r in _load_recents())
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
                winD._delete_project(rootD)
            assert storage.project_file(rootD).exists()
            assert any(r["path"] == rootD for r in _load_recents())
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                winD._delete_project(rootD)
            assert not os.path.exists(rootD)
            assert all(r["path"] != rootD for r in _load_recents())
        finally:
            shutil.rmtree(rootD, ignore_errors=True)

        from PySide6.QtGui import QPalette, QTextCursor

        from cocoon.core import stats as stats_core
        from cocoon.core.sound import set_sounds_enabled, sounds_enabled, typewriter
        from cocoon.ui.project_options import ProjectOptionsDialog
        from cocoon.ui.stats_dialog import StatsDialog
        from cocoon.ui.themes import current_theme, set_theme

        sample = "Il entra dans la salle. Le vent hurlait dehors ! — Qui es-tu ? demanda-t-il. Elle ne répondit pas."
        s = stats_core.analyze_text(sample)
        assert s["words"] > 10
        assert s["sentences"] == 5
        assert s["avg_sentence_len"] == round(s["words"] / 5, 2)
        assert 0.0 < s["ttr"] <= 1.0
        assert 0.0 <= s["readability"] <= 100.0
        assert s["dialogue_ratio"] == 0.2
        assert stats_core.count_syllables_fr("château") == 2
        assert stats_core.html_to_text("<p>Bonjour <b>monde</b></p>") == "Bonjour monde"

        hist0 = stats_core.load_history(root)
        assert len(hist0) >= 1
        entry = stats_core.record_snapshot(root, {"words": 42, "readability": 55.0})
        assert len(entry) in (len(hist0), len(hist0) + 1)
        assert stats_core.load_history(root)

        p_stats = win.project.total_stats()
        assert p_stats["words"] >= 1
        win._update_status()
        assert tr("project_total") in win.status.text()

        assert win.warmth_slider.maximum() == 40
        win.warmth_slider.setValue(65)
        assert win.warmth_slider.value() == 40
        assert win.project.get_editor_warmth() == 40
        assert Project.open(root).get_editor_warmth() == 40
        orange_style = win.editor.styleSheet()
        assert "background-color" in orange_style
        assert win.warmth_color_combo.count() == 2
        assert win.warmth_color_combo.currentData() == "orange"
        win.warmth_color_combo.setCurrentIndex(1)
        assert win.project.get_editor_warmth_color() == "green"
        assert Project.open(root).get_editor_warmth_color() == "green"
        assert win.warmth_color_combo.currentText() == tr("warmth_green")
        green_style = win.editor.styleSheet()
        assert "background-color" in green_style and green_style != orange_style
        win2w = MainWindow()
        win2w.show()
        assert win2w.open_project(root) is True
        assert win2w.warmth_slider.value() == 40
        assert win2w.warmth_color_combo.currentData() == "green"
        win2w.close_project()
        win.warmth_color_combo.setCurrentIndex(0)
        assert Project.open(root).get_editor_warmth_color() == "orange"

        dlg_opt = ProjectOptionsDialog(win.project)
        dlg_opt.name_edit.setText("Roman v2")
        assert dlg_opt.apply() == "Roman v2"
        assert Project.open(root).data["name"] == "Roman v2"
        dlg_opt2 = ProjectOptionsDialog(win.project)
        dlg_opt2.name_edit.setText("Test")
        assert dlg_opt2.apply() == "Test"
        assert Project.open(root).data["name"] == "Test"

        win._on_tree_clicked(win.tree.topLevelItem(0), 0)
        cursor = win.editor.textCursor()
        cursor.select(QTextCursor.SelectionType.Document)
        win.editor.setTextCursor(cursor)
        assert win.format_bar.size_box.minimumWidth() >= 50
        assert win.format_bar.font_box.minimumWidth() >= 100
        win.format_bar._toggle_bold(True)
        assert "font-weight" in win.editor.toHtml()
        with patch.object(QColorDialog, "getColor", return_value=QColor("#ff0000")):
            win.format_bar._pick_color()
        assert "#ff0000" in win.editor.toHtml()

        win._on_wiki_clicked(win.side.wiki_tree.topLevelItem(0), 0)
        win.side.wiki_edit.setPlainText("note wiki")
        wcur = win.side.wiki_edit.textCursor()
        wcur.select(QTextCursor.SelectionType.Document)
        win.side.wiki_edit.setTextCursor(wcur)
        win.side.wiki_format_bar._toggle_italic(True)
        assert "italic" in win.side.wiki_edit.toHtml()

        win.project.set_wikinode_content(w1["id"], "<p>note <b>riche</b></p>")
        win._on_wiki_order_changed()
        assert win.project.get_wikinode(w1["id"])["content"] == "<p>note <b>riche</b></p>"

        set_theme("light")
        assert current_theme() == "light"
        set_theme("dark")
        assert current_theme() == "dark"
        assert QApplication.instance().palette().color(QPalette.ColorRole.Window) == QColor("#2b2d30")
        set_theme("sepia")
        assert QApplication.instance().palette().color(QPalette.ColorRole.Window) == QColor("#efe6d0")
        from cocoon.ui.icons import RESOURCES_DIR
        from cocoon.ui.themes import THEMES, apply_theme, stylesheet_for
        assert "forest" in THEMES and len(THEMES) == 5
        assert (RESOURCES_DIR / "styles" / "forest.qss").exists()
        assert apply_theme("forest") == "forest"
        assert QApplication.instance().palette().color(QPalette.ColorRole.Window) == QColor("#1e2b1e")
        assert "#7cb342" in stylesheet_for("forest")
        ocean_qss = (RESOURCES_DIR / "styles" / "ocean.qss").read_text(encoding="utf-8")
        assert "QMenuBar { background-color: #16324f; color: #dce9f5; }" in ocean_qss
        assert "QMenu::item { color: #dce9f5; }" in ocean_qss
        assert len(win._theme_actions) == 5 and "forest" in win._theme_actions
        assert tr("theme_forest") == "Forêt"
        set_theme("light")
        assert current_theme() == "light"

        assert sounds_enabled() is False
        set_sounds_enabled(True)
        assert sounds_enabled() is True
        typewriter().play("key")
        typewriter().play("return")
        typewriter().play("space")
        set_sounds_enabled(False)
        assert sounds_enabled() is False

        win.toggle_focus()
        assert win._focus_mode
        assert not win.tree.isVisible() and not win.side.isVisible()
        assert not win.menuBar().isVisible()
        assert win.format_bar.isHidden() and win.warmth_bar.isHidden()
        win.toggle_focus()
        assert not win._focus_mode
        assert win.tree.isVisible() and win.side.isVisible()
        assert win.menuBar().isVisible()
        assert not win.format_bar.isHidden() and not win.warmth_bar.isHidden()

        dlg_stats = StatsDialog(win.project, win.current_doc_id, win.pending_docs)
        assert tr("stat_words") in dlg_stats.project_labels["words"].text()
        assert tr("stat_readability") in dlg_stats.node_labels["readability"].text()
        assert dlg_stats.history_table.rowCount() == len(stats_core.load_history(root))
        assert dlg_stats.radio_group.button(0) is dlg_stats.radio_node
        assert dlg_stats.radio_group.button(1) is dlg_stats.radio_project
        assert dlg_stats.radio_group.button(2) is dlg_stats.radio_stickers
        assert dlg_stats.stack.currentIndex() == 0
        assert dlg_stats.sticker_tabs.count() == len(dlg_stats.sticker_charts) == 7
        from cocoon.ui.stats_charts import BarChartWidget, PieChartWidget
        assert isinstance(dlg_stats.sticker_charts["words"], PieChartWidget)
        assert isinstance(dlg_stats.sticker_charts["chars"], PieChartWidget)
        assert isinstance(dlg_stats.sticker_charts["ttr"], BarChartWidget)
        assert isinstance(dlg_stats.sticker_charts["readability"], BarChartWidget)
        assert not dlg_stats.sticker_empty.isHidden() or dlg_stats.sticker_charts["words"]._items

        stA = win.project.add_sticker("#FF0000", "Urgent")
        stB = win.project.add_sticker("#00AA00", "À relire")
        win.project.set_node_sticker(n1["id"], stA["id"])
        win.project.set_node_sticker(n2["id"], stB["id"])
        overrides_st = {n["id"]: f"<p>Texte du node {n['title']} avec quelques mots en plus ici.</p>" for n in (n1, n2)}
        by_st = stats_core.stats_by_sticker(win.project, overrides_st)
        assert set(by_st) == {stA["id"], stB["id"]}
        assert by_st[stA["id"]]["label"] == "Urgent"
        assert by_st[stA["id"]]["color"] == "#FF0000"
        assert by_st[stA["id"]]["stats"]["words"] > 0
        dlg_st = StatsDialog(win.project, win.current_doc_id, overrides_st)
        dlg_st.radio_stickers.click()
        assert dlg_st.stack.currentIndex() == 2
        assert dlg_st.sticker_empty.isHidden()
        words_items = dlg_st.sticker_charts["words"]._items
        assert len(words_items) == 2
        assert {it[0] for it in words_items} == {"Urgent", "À relire"}
        ttr_items = dlg_st.sticker_charts["ttr"]._items
        assert len(ttr_items) == 2 and all("%" in it[3] for it in ttr_items)
        dlg_st.radio_project.click()
        assert dlg_st.stack.currentIndex() == 1
        win.project.remove_sticker(stA["id"])
        win.project.remove_sticker(stB["id"])

        from PySide6.QtGui import QTextBlockFormat

        from cocoon.core.project import DEFAULT_TAB_STOP_CM

        winE = MainWindow()
        winE.show()
        assert not winE.statusBar().isVisible()
        assert winE.home.btn_new.objectName() == "home_action"
        assert winE.home.recent_list.objectName() == "recent_list"
        from PySide6.QtWidgets import QWidget as _QWidget

        from cocoon.ui.home_page import HomePage
        from cocoon.ui.icons import HOME_DECOR_PATH

        assert HOME_DECOR_PATH.exists() and HOME_DECOR_PATH.suffix == ".png"
        assert "_background_pixmap" not in vars(HomePage)
        assert HomePage.paintEvent is _QWidget.paintEvent
        winH = MainWindow()
        winH.show()
        assert winH.home.panel.objectName() == "home_panel"
        winH.home.grab()
        from cocoon.core.recents import add_recent as _add_recent
        _add_recent(root, "TestRecent")
        winH.home.refresh()
        lst = winH.home.recent_list
        assert lst.count() >= 1
        from PySide6.QtWidgets import QAbstractItemView as _QAIV

        assert lst.selectionMode() == _QAIV.SelectionMode.NoSelection
        lst.setCurrentRow(0)
        assert lst.currentRow() == 0
        from PySide6.QtCore import QPoint as _QPoint
        empty_y = lst.sizeHintForRow(0) * lst.count() + 20
        lst.setFixedHeight(empty_y + 40)
        QTest.mouseClick(lst.viewport(), Qt.MouseButton.LeftButton, pos=_QPoint(10, empty_y))
        assert lst.selectedItems() == [] and lst.currentRow() == -1
        QTest.mouseClick(lst.viewport(), Qt.MouseButton.LeftButton, pos=_QPoint(10, 10))
        assert lst.selectedItems() == []
        QTest.mouseClick(winH.home, Qt.MouseButton.LeftButton, pos=_QPoint(10, 10))
        assert lst.selectedItems() == [] and lst.currentRow() == -1
        QTest.mouseClick(lst.viewport(), Qt.MouseButton.LeftButton, pos=_QPoint(10, 10))
        assert lst.selectedItems() == []
        decor = winH.home.decor_label
        assert decor.objectName() == "home_decor"
        assert not decor.pixmap().isNull() and decor.pixmap().hasAlpha()
        assert decor.isVisible()
        assert decor.pixmap().height() == 320
        assert winH.home.layout().indexOf(decor) == -1
        assert decor.x() <= 48 and decor.y() + decor.height() <= winH.home.height() + 1
        lst.setCurrentRow(0)
        assert lst.currentRow() == 0 and lst.selectedItems() == []
        QTest.mouseClick(winH.home, Qt.MouseButton.LeftButton, pos=_QPoint(70, winH.home.height() - 70))
        assert lst.selectedItems() == [] and lst.currentRow() == -1
        from cocoon.ui.icons import RESOURCES_DIR as _RES
        from cocoon.ui.themes import current_theme as _ct
        qss = (_RES / "styles" / f"{_ct()}.qss").read_text(encoding="utf-8")
        assert "::item:hover" in qss
        assert "#home_panel" in qss
        winH.close()
        assert tr("warmth_orange") == "Orange"
        assert winE.open_project(root) is True
        assert winE.statusBar().isVisible()
        assert not winE.editor.isEnabled() and not winE.format_bar.isEnabled()
        assert winE.format_bar.isHidden() and winE.warmth_bar.isHidden()
        assert winE.doc_header.isHidden() and winE.side.notes_container.isHidden()
        assert winE.doc_header.text() == "" and winE.side.notes_header.text() == tr("tab_notes")
        assert not winE.warmth_slider.isEnabled() and not winE.side.notes_edit.isEnabled()
        assert not winE.side.wiki_edit.isEnabled() and not winE.side.wiki_format_bar.isEnabled()
        assert winE.side.wiki_format_bar.isHidden()
        assert winE.tree.isEnabled()
        winE._on_tree_clicked(winE.tree.topLevelItem(0).child(0), 0)
        assert winE.editor.isEnabled() and winE.format_bar.isEnabled() and not winE.format_bar.isHidden()
        assert not winE.warmth_bar.isHidden() and winE.warmth_slider.isEnabled() and winE.side.notes_edit.isEnabled()
        clicked_item = winE.tree.topLevelItem(0).child(0)
        assert not winE.doc_header.isHidden() and not winE.side.notes_container.isHidden()
        assert clicked_item.text(0) in winE.doc_header.text()
        assert winE.side.notes_header.text() == f"{tr('tab_notes')} · {clicked_item.text(0)}"
        stN = winE.project.add_sticker("#123456", "TestCouleur")
        winE.project.set_node_sticker(winE.current_doc_id, stN["id"])
        winE._update_doc_header()
        assert "#123456" in winE.side.notes_header.styleSheet()
        winE.project.remove_sticker(stN["id"])
        winE._update_doc_header()
        assert winE.side.notes_header.styleSheet() == ""
        assert not winE.side.wiki_edit.isEnabled() and winE.side.wiki_format_bar.isHidden()
        winE._on_wiki_clicked(winE.side.wiki_tree.topLevelItem(0), 0)
        assert winE.side.wiki_edit.isEnabled() and winE.side.wiki_format_bar.isEnabled()
        assert not winE.side.wiki_format_bar.isHidden()
        winE.project.move_wikinode_to_trash(winE.current_wiki)
        winE.current_wiki = None
        winE._sync_editors_enabled()
        assert not winE.side.wiki_edit.isEnabled() and winE.side.wiki_format_bar.isHidden()

        with tempfile.TemporaryDirectory() as rootE:
            pE = Project.create(rootE, "Vide", "fr")
            winV = MainWindow()
            winV.show()
            assert winV.open_project(rootE) is True
            assert winV.statusBar().isVisible()
            assert not winV.editor.isEnabled() and not winV.format_bar.isEnabled()
            assert not winV.side.wiki_edit.isEnabled()
            pE.add_node(title="Chapitre")
            winV.project = pE
            winV._reload_tree()
            winV._on_tree_clicked(winV.tree.topLevelItem(0), 0)
            assert winV.editor.isEnabled()
            winV.close_project()
            assert not winV.statusBar().isVisible()

        winE._on_tree_clicked(winE.tree.topLevelItem(0), 0)
        cur = winE.editor.textCursor()
        cur.select(QTextCursor.SelectionType.Document)
        winE.editor.setTextCursor(cur)
        winE.format_bar._set_alignment(Qt.AlignmentFlag.AlignHCenter)
        assert winE.editor.document().begin().blockFormat().alignment() & Qt.AlignmentFlag.AlignHCenter
        winE.format_bar._set_alignment(Qt.AlignmentFlag.AlignJustify)
        assert winE.editor.document().begin().blockFormat().alignment() & Qt.AlignmentFlag.AlignJustify
        winE.format_bar._indent_step(0.5)
        assert winE.editor.document().begin().blockFormat().textIndent() == 0.5
        winE.format_bar._set_line_height(150.0)
        bf = winE.editor.document().begin().blockFormat()
        assert int(bf.lineHeightType()) == QTextBlockFormat.LineHeightTypes.ProportionalHeight.value
        assert bf.lineHeight() == 150.0
        winE.format_bar._set_space_after(12)
        assert winE.editor.document().begin().blockFormat().bottomMargin() == 16.0

        assert Project.open(root).get_tab_stop_cm() == DEFAULT_TAB_STOP_CM == 1.25
        assert winE.editor.document().defaultTextOption().tabStopDistance() > 0
        dlg_t = ProjectOptionsDialog(winE.project)
        dlg_t.tab_spin.setValue(2.0)
        dlg_t.name_edit.setText("Test")
        dlg_t.apply()
        assert Project.open(root).get_tab_stop_cm() == 2.0
        winE._apply_tab_stops()
        px2 = winE.editor.document().defaultTextOption().tabStopDistance()
        winE.project.set_tab_stop_cm(DEFAULT_TAB_STOP_CM)
        winE._apply_tab_stops()
        assert winE.editor.document().defaultTextOption().tabStopDistance() < px2

        titles = [a.text() for a in winE.menuBar().actions()]
        assert tr("menu_sound") in titles
        sound_menu = next(a.menu() for a in winE.menuBar().actions() if a.text() == tr("menu_sound"))
        assert winE.action_sounds in sound_menu.actions()
        view_menu = next(a.menu() for a in winE.menuBar().actions() if a.text() == tr("menu_view"))
        assert winE.action_sounds not in view_menu.actions()

        with tempfile.TemporaryDirectory() as rootNB:
            pNB = Project.create(rootNB, "SansBackup", "fr")
            pNB.add_node(title="Ch")
            winNB = MainWindow()
            winNB.show()
            assert winNB.open_project(rootNB) is True
            assert not winNB.backup_open_menu.isEnabled()
            entry_nb = backup_mod.create_backup(rootNB, "b1")
            winNB._reload_backup_menu()
            assert winNB.backup_open_menu.isEnabled()
            assert len(winNB.backup_open_menu.actions()) == 1
            backup_mod.delete_backup(rootNB, entry_nb["id"])
            winNB._reload_backup_menu()
            assert not winNB.backup_open_menu.isEnabled()

        from cocoon.ui.themes import stylesheet_for

        for theme in ("light", "dark", "sepia", "ocean"):
            qss = stylesheet_for(theme)
            assert "HomePage QToolButton" in qss
            assert "HomePage QToolButton:disabled" in qss

        winE._on_tree_clicked(winE.tree.topLevelItem(0), 0)
        winE.editor.blockSignals(True)
        winE.editor.clear()
        winE.editor.blockSignals(False)
        assert Project.open(root).get_enter_indent() is True
        QTest.keyClick(winE.editor, Qt.Key.Key_Return)
        assert "\t" in winE.editor.toPlainText()
        dlg_e = ProjectOptionsDialog(winE.project)
        dlg_e.enter_check.setChecked(False)
        dlg_e.name_edit.setText("Test")
        dlg_e.apply()
        assert Project.open(root).get_enter_indent() is False
        winE._apply_tab_stops()
        winE.editor.blockSignals(True)
        winE.editor.clear()
        winE.editor.blockSignals(False)
        QTest.keyClick(winE.editor, Qt.Key.Key_Return)
        assert "\t" not in winE.editor.toPlainText()
        winE.project.set_enter_indent(True)
        winE._apply_tab_stops()
        assert winE.editor._enter_indent is True

        from PySide6.QtGui import QFont

        from cocoon.core.fonts import DEFAULT_FONT, MANUSCRIPT_FONTS

        assert DEFAULT_FONT in MANUSCRIPT_FONTS
        assert Project.open(root).get_default_font() == DEFAULT_FONT
        dlg_f = ProjectOptionsDialog(winE.project)
        dlg_f.font_box.setCurrentText("Courier New")
        dlg_f.name_edit.setText("Test")
        dlg_f.apply()
        assert Project.open(root).get_default_font() == "Courier New"
        winE._apply_default_font()
        assert winE.editor.document().defaultFont().family() == QFont("Courier New").family()
        winE.project.set_default_font(DEFAULT_FONT)
        winE._apply_default_font()
        assert winE.editor.document().defaultFont().family() == QFont(DEFAULT_FONT).family()

        winE._on_tree_clicked(winE.tree.topLevelItem(0), 0)
        cur = winE.editor.textCursor()
        cur.select(QTextCursor.SelectionType.Document)
        winE.editor.setTextCursor(cur)
        winE.format_bar._apply_font(QFont("Georgia"))
        assert "Georgia" in winE.editor.toHtml()

        assert winE.format_bar.with_paragraph is True
        assert winE.format_bar.para_btn is not None and len(winE.format_bar._align_actions) == 4
        assert winE.side.wiki_format_bar.with_paragraph is False
        assert winE.side.wiki_format_bar.para_btn is None
        assert winE.side.wiki_format_bar._align_actions == {}
        assert winE.side.wiki_format_bar.btn_bold is not None

        fb = winE.format_bar.font_box
        assert fb.isEditable()
        comp = fb.completer()
        assert comp is not None
        assert comp.filterMode() == Qt.MatchFlag.MatchContains
        assert comp.caseSensitivity() == Qt.CaseSensitivity.CaseInsensitive
        assert "Times New Roman" in comp.model().stringList() or len(comp.model().stringList()) > 0

        sp = winE.side
        assert not sp.wiki_tree.isHidden() and sp.wiki_toggle.text() == "◂"
        sp.toggle_wiki_tree()
        assert sp.wiki_tree.isHidden() and sp.wiki_toggle.text() == "▸"
        sp.toggle_wiki_tree()
        assert not sp.wiki_tree.isHidden() and sp.wiki_toggle.text() == "◂"

        winE._on_tree_clicked(winE.tree.topLevelItem(0), 0)
        assert winE.current_doc_id is not None and not winE.format_bar.isHidden()
        winE._reload_tree()
        assert winE.current_doc_id is not None
        winE.tree.clearSelection()
        winE._on_tree_selection_changed()
        assert winE.current_doc_id is None
        assert winE.format_bar.isHidden() and not winE.editor.isEnabled()
        winE._on_tree_clicked(winE.tree.topLevelItem(0), 0)
        assert winE.current_doc_id is not None and not winE.format_bar.isHidden()

        wnew = winE.project.add_wikinode(title="Wikinode test")
        winE._reload_wiki()
        winE._on_wiki_clicked(winE.side.wiki_tree.find_item(wnew["id"]), 0)
        assert winE.current_wiki == wnew["id"] and not winE.side.wiki_format_bar.isHidden()
        winE.side.wiki_tree.clearSelection()
        winE._on_wiki_selection_changed()
        assert winE.current_wiki is None and winE.side.wiki_format_bar.isHidden()

        from PySide6.QtGui import QTextCharFormat

        from cocoon.core import spell as spell_core
        from cocoon.core.spell import SpellChecker

        assert "fr" in spell_core.available_languages()
        assert "en" in spell_core.available_languages()
        sc = SpellChecker("fr")
        assert sc.active
        assert sc.check("maison") and sc.check("château")
        assert not sc.check("maisonn")
        assert isinstance(sc.suggest("maisonn"), list) and len(sc.suggest("maisonn")) > 0
        sc.add_user_word("maisonn")
        assert sc.check("maisonn")
        sc_en = SpellChecker("en")
        assert sc_en.active and sc_en.check("house") and not sc_en.check("houze")

        winS = MainWindow()
        winS.show()
        assert winS.open_project(root) is True
        winS._on_tree_clicked(winS.tree.topLevelItem(0).child(0), 0)
        winS._refresh_spell_checker()
        assert winS._spell_checker is not None and winS._spell_checker.active
        winS.editor.setPlainText("maisonn bleue")
        _c = winS.editor.textCursor()
        _c.setPosition(2)
        winS.editor.setTextCursor(_c)
        menu = winS._build_editor_context_menu(winS.editor.cursorRect(_c).center())
        texts = [a.text() for a in menu.actions()]
        assert "maison" in texts
        assert tr("spell_add_dict") in texts
        sugg = next(a for a in menu.actions() if a.text() == "maison")
        sugg.trigger()
        assert winS.editor.toPlainText() == "maison bleue"
        winS.close()

        assert Project.open(root).get_spell_lang() == "fr"
        winE.project.set_spell_lang("en")
        assert Project.open(root).get_spell_lang() == "en"
        winE.project.set_spell_lang("fr")
        assert Project.open(root).get_spell_lang() == "fr"

        winE.project.add_user_word("Zorglub")
        assert "Zorglub" in Project.open(root).load_user_words()
        winE._refresh_spell_checker()
        assert winE._spell_checker.active
        assert winE._spell_checker.check("Zorglub")
        assert not winE._spell_checker.check("maisonn")

        winE._on_tree_clicked(winE.tree.topLevelItem(0), 0)
        winE.editor.blockSignals(True)
        winE.editor.setPlainText("maison maisonn château")
        winE.editor.blockSignals(False)
        winE.spell_highlighter.rehighlight()
        formats = winE.editor.document().firstBlock().layout().formats()
        assert any(fr.format.underlineStyle() == QTextCharFormat.UnderlineStyle.WaveUnderline for fr in formats)

        view_menu2 = next(a.menu() for a in winE.menuBar().actions() if a.text() == tr("menu_view"))
        assert winE.action_spell in view_menu2.actions() and winE.action_spell.isCheckable()
        assert spell_core.spell_enabled() is True
        winE._set_spell_enabled(False)
        assert spell_core.spell_enabled() is False
        winE._set_spell_enabled(True)
        assert spell_core.spell_enabled() is True
        assert "fr" in winE._spell_lang_actions and "en" in winE._spell_lang_actions

        from cocoon.core import prefs
        from cocoon.ui.autocomplete import WordAutocompleter
        from cocoon.ui.editor import Editor

        ed = Editor()
        ed.resize(600, 400)
        ed.show()
        QApplication.processEvents()
        ed.set_autocompleter(WordAutocompleter(ed, lambda: ["maison", "mairie", "chien"], prefs.ac_enabled, prefs.ac_min_chars))
        QTest.keyClicks(ed, "ma")
        assert ed._autocompleter.popup.isVisible()
        items = [ed._autocompleter.popup.item(i).text() for i in range(ed._autocompleter.popup.count())]
        assert "maison" in items and "mairie" in items and "chien" not in items
        QTest.keyClick(ed, Qt.Key.Key_Return)
        assert ed.toPlainText() == "maison"
        QTest.keyClicks(ed, "zz")
        assert not ed._autocompleter.popup.isVisible()
        QTest.keyClick(ed, Qt.Key.Key_Escape)
        prefs.set_ac_min_chars(3)
        ed.setPlainText("")
        QTest.keyClicks(ed, "ma")
        assert not ed._autocompleter.popup.isVisible()
        QTest.keyClicks(ed, "i")
        assert ed._autocompleter.popup.isVisible()
        prefs.set_ac_min_chars(2)
        prefs.set_ac_enabled(False)
        ed.setPlainText("")
        QTest.keyClicks(ed, "ma")
        assert not ed._autocompleter.popup.isVisible()
        prefs.set_ac_enabled(True)

        ac = ed._autocompleter
        ac._prefix = "Ae"
        assert ac._match_first_letter_case("Aeliana") == "Aeliana"
        ac._prefix = "ae"
        assert ac._match_first_letter_case("Aeliana") == "aeliana"
        ac._prefix = ""
        assert ac._match_first_letter_case("Aeliana") == "Aeliana"
        ed2 = Editor()
        ed2.resize(600, 400)
        ed2.show()
        QApplication.processEvents()
        ed2.set_autocompleter(WordAutocompleter(ed2, lambda: ["Aeliana", "Aelfric"], prefs.ac_enabled, prefs.ac_min_chars))
        QTest.keyClicks(ed2, "Ae")
        QTest.keyClick(ed2, Qt.Key.Key_Return)
        assert ed2.toPlainText() == "Aeliana"
        ed2.setPlainText("")
        QTest.keyClicks(ed2, "ae")
        QTest.keyClick(ed2, Qt.Key.Key_Return)
        assert ed2.toPlainText() == "aeliana"

        # filtrage dynamique : chaque lettre raffine les propositions ; mot hors liste = popup fermé, texte conservé
        ed2.setPlainText("")
        QTest.keyClicks(ed2, "Ae")
        assert ed2._autocompleter.popup.isVisible() and ed2._autocompleter.popup.count() == 2
        QTest.keyClicks(ed2, "l")
        assert ed2._autocompleter.popup.count() == 2
        QTest.keyClicks(ed2, "f")
        assert ed2._autocompleter.popup.count() == 1
        QTest.keyClicks(ed2, "z")
        assert not ed2._autocompleter.popup.isVisible()
        assert ed2.toPlainText() == "Aelfz"
        QTest.keyClick(ed2, Qt.Key.Key_Return)
        assert ed2.toPlainText().startswith("Aelfz\n")
        ed.setPlainText("")
        QTest.keyClicks(ed, "Ma")
        QTest.keyClick(ed, Qt.Key.Key_Return)
        assert ed.toPlainText() == "Maison"

        assert Project.open(root).get_glossary() == []
        winE.side.words_edit.setText("Aeliana")
        winE.side.words_add_btn.click()
        assert "Aeliana" in Project.open(root).get_glossary()
        assert winE.side.words_list.count() == 1
        assert "aeliana" in [w.lower() for w in winE._autocomplete_words()]
        winE._on_word_remove("Aeliana")
        assert Project.open(root).get_glossary() == []
        assert winE.side.words_list.count() == 0

        # les mots du glossaire sont ignorés par le correcteur (pas soulignés)
        chk = winE._spell_checker
        if chk is not None and chk.active:
            assert chk.check("xylophene") is False
            winE._on_word_add("xylophene")
            assert winE._spell_checker.check("xylophene") is True
            winE._on_word_remove("xylophene")
            assert winE._spell_checker.check("xylophene") is False

        view_menu3 = next(a.menu() for a in winE.menuBar().actions() if a.text() == tr("menu_view"))
        assert winE.action_autocomplete in view_menu3.actions() and winE.action_autocomplete.isCheckable()
        assert tr("tab_glossary") in [winE.side.tabs.tabText(i) for i in range(winE.side.tabs.count())]
        assert tr("tab_wiki") in [winE.side.tabs.tabText(i) for i in range(winE.side.tabs.count())]
        assert winE.side.tabs.count() == 2

        winS = MainWindow()
        winS.show()
        assert winS.open_project(root) is True
        assert winS.save_indicator.objectName() == "save_indicator"
        assert winS.save_indicator.isHidden()
        winS._set_save_mode("manual")
        winS._on_tree_clicked(winS.tree.topLevelItem(0), 0)
        QTest.keyClicks(winS.editor, "CTRLS_TEST")
        assert winS.dirty and winS.save_indicator.isVisible()
        file_menu_s = next(a.menu() for a in winS.menuBar().actions() if a.text() == tr("menu_file"))
        save_actions = [a for a in file_menu_s.actions() if a.shortcut().toString() == "Ctrl+S"]
        assert len(save_actions) == 1
        save_actions[0].trigger()
        assert not winS.dirty and winS.save_indicator.isHidden()
        assert "CTRLS_TEST" in storage.read_document(root, winS.current_doc_id)
        QTest.keyClicks(winS.editor, "ENCORE")
        assert winS.dirty and winS.save_indicator.isVisible()
        winS.save_all()
        assert not winS.save_indicator.isVisible()
        winS._set_save_mode("auto")
        winS.close_project()
        assert winS.save_indicator.isHidden()

        winX = MainWindow()
        winX.show()
        pX = Project.create(tempfile.mkdtemp(), "Arbo", "fr")
        parent = pX.add_node(title="Partie")
        pX.add_node(parent["id"], "Chapitre 1")
        assert winX.open_project(pX.root) is True
        top0 = winX.tree.topLevelItem(0)
        assert top0.childCount() >= 1 and top0.isExpanded()
        wX = pX.add_wikinode(title="Lore")
        pX.add_wikinode(wX["id"], "Magie")
        winX.close_project()
        assert winX.open_project(pX.root) is True
        assert winX.tree.topLevelItem(0).isExpanded()
        assert winX.side.wiki_tree.topLevelItem(0).isExpanded()
        winX.close_project()

        from cocoon.ui.character_dialog import CharacterDialog

        winCh = MainWindow()
        winCh.show()
        assert winCh.open_project(root) is True
        panel = winCh.characters_panel
        assert panel.list.count() == 1
        p_ch = Project.open(root)
        assert p_ch.list_characters() == []
        c1 = p_ch.add_character("Aeliana", "127", "Elfe")
        assert p_ch.get_character(c1["id"])["name"] == "Aeliana"
        assert Project.open(root).list_characters()[0]["age"] == "127"
        assert p_ch.update_character(c1["id"], "Aeliana V.", "128", "Elfe ancienne")
        assert Project.open(root).get_character(c1["id"])["name"] == "Aeliana V."
        assert p_ch.update_character("inconnu", "x", "", "") is False
        panel.set_project(p_ch)
        assert panel.list.count() == 1

        def fill_kael(dlg):
            dlg.name_edit.setText("Kael")
            dlg.age_edit.setText("30")
            dlg.desc_edit.setPlainText("Guerrier")
            return 1

        with patch.object(CharacterDialog, "exec", fill_kael):
            panel._on_add()
        assert panel.list.count() == 2
        chars = {c["name"]: c for c in Project.open(root).list_characters()}
        assert "Kael" in chars and chars["Kael"]["age"] == "30" and chars["Kael"]["description"] == "Guerrier"

        with patch.object(CharacterDialog, "exec", lambda dlg: 0):
            panel._on_add()
        assert panel.list.count() == 2

        cid = chars["Kael"]["id"]

        def edit_kael(dlg):
            dlg.name_edit.setText("Kael le Bravache")
            return 1

        with patch.object(CharacterDialog, "exec", edit_kael):
            assert panel._open_sheet(cid) is True
        assert Project.open(root).get_character(cid)["name"] == "Kael le Bravache"

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            panel._on_delete(cid, "Kael")
        assert Project.open(root).get_character(cid) is not None
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            panel._on_delete(cid, "Kael")
        assert Project.open(root).get_character(cid) is None
        assert panel.list.count() == 1
        assert p_ch.remove_character(cid) is False

        # --- pastilles (stickers) sur les personnages ---
        s1 = p_ch.add_sticker("#e8862e", "Important")
        assert p_ch.get_character(c1["id"]).get("sticker") is None
        assert p_ch.set_character_sticker(c1["id"], s1["id"]) is True
        assert Project.open(root).get_character(c1["id"])["sticker"] == s1["id"]
        assert p_ch.set_character_sticker("inconnu", s1["id"]) is False
        assert p_ch.update_character(c1["id"], "Aeliana", "127", "desc", s1["id"]) is True
        assert Project.open(root).get_character(c1["id"])["sticker"] == s1["id"]
        dlg = CharacterDialog(p_ch.get_character(c1["id"]), p_ch.list_stickers())
        assert dlg.sticker_combo.count() == 2 and dlg.sticker_combo.currentData() == s1["id"]
        dlg.sticker_combo.setCurrentIndex(0)
        assert dlg.apply()["sticker"] is None
        panel.refresh()
        item0 = panel.list.item(0)
        menu_c = panel._build_context_menu(item0)
        assert any(a.text() == tr("sticker_menu") for a in menu_c.actions())
        sub = menu_c.actions()[0].menu()
        assert sub is not None and sub.actions()[0].text() == tr("no_sticker")
        assert p_ch.set_character_sticker(c1["id"], None) is True
        assert Project.open(root).get_character(c1["id"])["sticker"] is None

        panel.set_project(None)
        assert panel.list.count() == 0 and not panel.btn_add.isEnabled()
        panel.set_project(winCh.project)
        assert panel.list.count() == 1
        from PySide6.QtWidgets import QAbstractItemView as _QAIV

        assert panel.list.selectionMode() == _QAIV.SelectionMode.NoSelection
        QTest.mouseClick(panel.list.viewport(), Qt.MouseButton.LeftButton, pos=_QPoint(10, 10))
        assert panel.list.selectedItems() == [] and panel.list.currentRow() == -1
        winCh.close_project()
        assert winCh.characters_panel.list.count() == 0

        # --- v1.6 : recherche (backend core/search.py) ---
        from cocoon.core.search import (
            excerpt_around,
            find_positions,
            replace_in_documents,
            replace_in_html,
            search_nodes,
            search_wiki_nodes,
        )

        assert find_positions("Bonjour le monde, bonjour !", "bonjour") == [(0, 7), (18, 25)]
        assert find_positions("Bonjour", "bonjour", case_sensitive=True) == []
        assert find_positions("", "x") == [] and find_positions("abc", "") == []
        assert excerpt_around("abcdefghij", 2, 4, radius=2) == "abcdef\u2026"
        new_html, n = replace_in_html("<p>Bonjour <b>monde</b> bonjour</p>", "bonjour", "salut")
        assert n == 2 and "salut" in new_html and "bonjour" not in new_html.lower()
        assert "monde" in new_html and "font-weight" in new_html
        new_html_cs, n_cs = replace_in_html("<p>Bonjour bonjour</p>", "bonjour", "salut", case_sensitive=True)
        assert n_cs == 1 and "Bonjour" in new_html_cs and "salut" in new_html_cs
        assert replace_in_html("<p>abc</p>", "", "x") == ("<p>abc</p>", 0)

        res = search_nodes(win.project, "monde", win.pending_docs)
        assert len(res) == 1 and res[0]["id"] == n2["id"] and res[0]["count"] == 1 and "monde" in res[0]["excerpt"]
        assert search_nodes(win.project, "") == []
        changed = replace_in_documents(win.project, "monde", "terre", win.pending_docs)
        assert list(changed) == [n2["id"]] and changed[n2["id"]][1] == 1 and "terre" in changed[n2["id"]][0]
        res_w = search_wiki_nodes(win.project, "riche")
        assert len(res_w) == 1 and res_w[0]["id"] == w1["id"] and res_w[0]["count"] == 1

        # --- v1.6 : barre de recherche de l'éditeur (Ctrl+F) ---
        assert win.action_find.shortcut().toString() == "Ctrl+F"
        assert win.action_find_project.shortcut().toString() == "Ctrl+Shift+F"
        win.editor.setPlainText("alpha beta alpha gamma alpha")
        win.open_find_bar()
        assert win.find_bar.isVisible()
        win.find_bar.search_edit.setText("alpha")
        assert len(win.find_bar._matches) == 3
        assert win.find_bar.count_label.text() == "1/3"
        assert len(win.editor.extraSelections()) == 3
        win.find_bar.next_match()
        assert win.find_bar.count_label.text() == "2/3"
        win.find_bar.prev_match()
        assert win.find_bar.count_label.text() == "1/3"
        win.find_bar.replace_edit.setText("ALPHA")
        assert win.find_bar.replace_all() == 3
        assert win.editor.toPlainText().count("ALPHA") == 3
        win.editor.setPlainText("un deux un")
        win.find_bar.search_edit.setText("un")
        win.find_bar.replace_edit.setText("X")
        assert win.find_bar.replace_current() == 1
        assert win.editor.toPlainText() == "X deux un"
        win.find_bar.close_bar()
        assert not win.find_bar.isVisible() and win.editor.extraSelections() == []

        # --- v1.6 : recherche projet (Ctrl+Maj+F) + tout remplacer ---
        win.project.save_document(n2["id"], "<p>Le mot rare xylophone43 apparait ici.</p>")
        assert not win.project_search.isVisible()
        win.toggle_project_search()
        assert win.project_search.isVisible()
        win.project_search.search_edit.setText("xylophone43")
        assert win.project_search.results.count() == 1
        win._open_node_from_search(n2["id"])
        assert win.current_doc_id == n2["id"]
        assert win.tree.currentItem() is not None and win.tree.currentItem().data(0, ROLE_ID) == n2["id"]
        win._replace_all_in_project("xylophone43", "remplace99")
        assert "remplace99" in win.project.load_document(n2["id"])
        assert "remplace99" in win.editor.toPlainText()
        win.toggle_project_search()
        assert not win.project_search.isVisible()

        # --- v1.6 : recherche wiki ---
        win._on_wiki_search("riche")
        assert win.side.wiki_search.results.count() == 1
        win._open_wiki_from_search(w1["id"])
        assert win.current_wiki == w1["id"]
        win._on_wiki_search("")
        assert win.side.wiki_search.results.count() == 0

        # --- v1.6 : barre de recherche ancrée EN BAS de la zone d'édition ---
        win.open_find_bar()
        win.resize(1000, 700)
        QApplication.processEvents()
        assert win.find_bar.y() > win.editor_container.height() // 2
        win.find_bar._toggle_replace_row()
        QApplication.processEvents()
        assert win.find_bar.replace_row.isVisible()
        assert win.find_bar.search_edit.width() >= 150
        assert win.find_bar.replace_edit.width() >= 150
        assert win.find_bar.replace_all_btn.width() >= 110
        win.find_bar._toggle_replace_row()
        win.find_bar.close_bar()

        # --- v1.6 : mini-correcteur de confusions (grammaire 100 % local) ---
        from cocoon.core.grammar import grammar_suggestions, neighbors_at

        assert ("à", grammar_suggestions("a", "vais", "paris")[0][1]) == grammar_suggestions("a", "vais", "paris")[0]
        assert grammar_suggestions("a", "il", "mangé") == []
        assert grammar_suggestions("sa", "", "va")[0][0] == "ça"
        assert grammar_suggestions("peu", "il", "")[0][0] == "peut"
        assert grammar_suggestions("parmis")[0][0] == "parmi"
        assert grammar_suggestions("ou")[0][0] == "où"
        assert grammar_suggestions("mange", "il", "") == []
        assert neighbors_at("Je vais a Paris", 8, 1) == ("vais", "Paris")
        win.editor.setPlainText("Je vais a Paris")
        _cur = win.editor.textCursor()
        _idx = win.editor.toPlainText().index(" a ") + 1
        _cur.setPosition(_idx)
        _cur.setPosition(_idx + 1, _QTC2.MoveMode.KeepAnchor)
        win.editor.setTextCursor(_cur)
        _rect = win.editor.cursorRect(_cur)
        _menu = win._build_editor_context_menu(_rect.center())
        _texts = [a.text() for a in _menu.actions()]
        assert any(t.startswith("à") for t in _texts), _texts

        # --- autocomplétion = glossaire UNIQUEMENT ---
        win.project.save_document(n2["id"], "<p>mylene mylene mylene</p>")
        assert "mylene" not in [w.lower() for w in win._autocomplete_words()]
        win._on_word_add("mylene")
        assert "mylene" in [w.lower() for w in win._autocomplete_words()]
        win._on_word_remove("mylene")
        assert "mylene" not in [w.lower() for w in win._autocomplete_words()]

        # --- gestionnaire de stickers dans le menu Projet ---
        _proj_menu = next(a.menu() for a in win.menuBar().actions() if a.text() == tr("menu_project"))
        assert any(a.text() == tr("manage_stickers") for a in _proj_menu.actions())
        from cocoon.ui.sticker_dialog import StickerDialog
        with patch.object(StickerDialog, "exec", lambda dlg: 1):
            win._menu_manage_stickers()
        winN = MainWindow()
        with patch.object(QMessageBox, "warning") as _w:
            winN._menu_manage_stickers()
            assert _w.called

        # --- illustration accueil en couche inférieure (sous la liste des récents) ---
        win.home.resize(420, 360)
        QApplication.processEvents()
        _pix = win.home.decor_label.pixmap()
        assert _pix is not None and not _pix.isNull()
        _c = _QPoint(24 + _pix.width() // 2, win.home.height() - 24 - _pix.height() // 2)
        assert win.home.childAt(_c) is not win.home.decor_label

        # --- v1.7 : board visuel (backend core/board.py + UI) ---
        from cocoon.core import board as board_core
        from PySide6.QtGui import QPixmap as _QPixmap
        img_path = os.path.join(root, "img_test.png")
        _QPixmap(40, 30).save(img_path)
        p_b = win.project
        assert p_b.list_board_images() == []
        e1 = p_b.add_board_image(img_path)
        assert os.path.exists(os.path.join(root, "board", e1["file"]))
        assert p_b.list_board_images()[0]["id"] == e1["id"]
        assert p_b.set_board_image_geom(e1["id"], x=10, y=20, scale=2.0) is True
        e = board_core.get_image(p_b.data, e1["id"])
        assert e["x"] == 10 and e["y"] == 20 and e["scale"] == 2.0
        assert p_b.set_board_image_geom("inconnu", x=1) is False
        assert p_b.remove_board_image(e1["id"]) is True
        assert not os.path.exists(os.path.join(root, "board", e1["file"]))
        assert p_b.list_board_images() == []

        winN2 = MainWindow()
        assert winN2.btn_board.text() == "🗺" and not winN2.btn_board.isEnabled()
        assert win.btn_board.isEnabled()
        win._open_board()
        dlg = win._board_dialog
        assert dlg is not None and dlg.isVisible()
        entries = dlg.add_image_files([img_path])
        assert len(entries) == 1
        item = next(i for i in dlg.scene.items() if hasattr(i, "entry_id"))
        assert item.entry_id == entries[0]["id"]
        item.setPos(120, 80)
        e = board_core.get_image(win.project.data, entries[0]["id"])
        assert e["x"] == 120 and e["y"] == 80
        dlg.scene.clearSelection()
        item.setSelected(True)
        dlg._scale_selected(2.0)
        assert board_core.get_image(win.project.data, entries[0]["id"])["scale"] == 2.0
        dlg.bg_combo.setCurrentIndex(1)
        assert dlg.view._grid is True
        dlg._delete_selected()
        assert win.project.list_board_images() == []

        # --- v1.7 : resize d'une image à la souris (poignée) ---
        from cocoon.ui.board_dialog import BoardItem, BoardFrame
        entries2 = dlg.add_image_files([img_path])
        item2 = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == entries2[0]["id"])
        item2.setSelected(True)
        assert item2.handle.isVisible()
        item2.handle.setPos(item2.pixmap().width() * 3, item2.pixmap().height() * 3)
        QApplication.processEvents()
        assert board_core.get_image(win.project.data, entries2[0]["id"])["scale"] == 3.0
        item2.setSelected(False)
        assert not item2.handle.isVisible()

        # --- v1.7 : encadrements (titre, couleur, pointillé, déplacement, resize, suppression) ---
        fe = dlg.add_frame(title="Chapitre 1", color="#3aa0ff", dashed=True)
        assert win.project.list_board_frames()[0]["id"] == fe["id"]
        frame = next(i for i in dlg.scene.items() if isinstance(i, BoardFrame))
        assert frame.title_item.toPlainText() == "Chapitre 1"
        assert frame.pen().style() == Qt.PenStyle.DashLine
        dlg.rename_frame(fe["id"], "Acte I")
        assert board_core.get_frame(win.project.data, fe["id"])["title"] == "Acte I"
        assert frame.title_item.toPlainText() == "Acte I"
        dlg.set_frame_color(fe["id"], "#ff0000")
        assert board_core.get_frame(win.project.data, fe["id"])["color"] == "#ff0000"
        dlg.set_frame_dashed(fe["id"], False)
        assert frame.pen().style() == Qt.PenStyle.SolidLine
        frame.setSelected(True)
        frame.handle.setPos(500, 400)
        e = board_core.get_frame(win.project.data, fe["id"])
        assert e["w"] == 500 and e["h"] == 400
        frame.setPos(50, 60)
        e = board_core.get_frame(win.project.data, fe["id"])
        assert e["x"] == 50 and e["y"] == 60
        # barre contextuelle : visible quand un cadre est sélectionné, avec icônes de style
        dlg.scene.clearSelection()
        assert not dlg.frame_controls.isVisible()
        frame.setSelected(True)
        QApplication.processEvents()
        assert dlg.frame_controls.isVisible()
        assert dlg.frame_style_combo.count() == 2
        assert not dlg.frame_style_combo.itemIcon(0).isNull() and not dlg.frame_style_combo.itemIcon(1).isNull()
        # édition inline du titre (double-clic) persistée
        frame.title_item.setPlainText("Nouveau titre")
        QApplication.processEvents()
        assert board_core.get_frame(win.project.data, fe["id"])["title"] == "Nouveau titre"
        # le titre reste en haut à gauche après ajustement du cadre au contenu
        e_x = dlg.add_image_files([img_path])[0]
        item_x = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == e_x["id"])
        item_x.setPos(frame.sceneBoundingRect().center())
        dlg._assign_item_to_frame(item_x)
        assert frame.rect().x() == 0 and frame.rect().y() == 0
        assert frame.title_item.pos().x() == 4 and frame.title_item.pos().y() == -20
        dlg.delete_frame(fe["id"])
        assert win.project.list_board_frames() == []

        # --- v1.7 : groupement (G), déplacer un cadre déplace ses images, glisser dans un cadre, pan Alt ---
        e_a = dlg.add_image_files([img_path])[0]
        e_b = dlg.add_image_files([img_path])[0]
        items_ab = [i for i in dlg.scene.items() if isinstance(i, BoardItem)]
        items_ab[0].setPos(0, 0)
        items_ab[1].setPos(200, 150)
        dlg.scene.clearSelection()
        items_ab[0].setSelected(True)
        items_ab[1].setSelected(True)
        gentry = dlg.group_selected()
        assert gentry is not None and set(gentry["images"]) == {e_a["id"], e_b["id"]}
        _rect = items_ab[0].sceneBoundingRect().united(items_ab[1].sceneBoundingRect())
        assert abs(gentry["x"] - (_rect.left() - 16)) < 0.01
        assert abs(gentry["w"] - (_rect.width() + 32)) < 0.01
        gframe = next(f for f in dlg.scene.items() if isinstance(f, BoardFrame) and f.entry_id == gentry["id"])
        x0 = board_core.get_image(win.project.data, e_a["id"])["x"]
        gframe.setPos(gframe.pos().x() + 50, gframe.pos().y() + 30)
        assert board_core.get_image(win.project.data, e_a["id"])["x"] == x0 + 50
        e_c = dlg.add_image_files([img_path])[0]
        item_c = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == e_c["id"])
        item_c.setPos(gframe.sceneBoundingRect().center())
        dlg._assign_item_to_frame(item_c)
        assert e_c["id"] in board_core.get_frame(win.project.data, gentry["id"])["images"]
        item_c.setPos(5000, 5000)
        dlg._assign_item_to_frame(item_c)
        assert e_c["id"] not in board_core.get_frame(win.project.data, gentry["id"])["images"]
        h0 = dlg.view.horizontalScrollBar().value()
        v0 = dlg.view.verticalScrollBar().value()
        QTest.mousePress(dlg.view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.AltModifier, _QPoint(100, 100))
        QTest.mouseMove(dlg.view.viewport(), _QPoint(140, 130))
        QTest.mouseRelease(dlg.view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.AltModifier, _QPoint(140, 130))
        assert (dlg.view.horizontalScrollBar().value(), dlg.view.verticalScrollBar().value()) != (h0, v0)

        # --- v1.7 : blocs de texte + icônes des boutons d'ajout ---
        from cocoon.ui.board_dialog import BoardTextItem
        assert not dlg.btn_add.icon().isNull() and not dlg.btn_frame.icon().isNull() and not dlg.btn_text.icon().isNull()
        te = dlg.add_text("Titre")
        titem = next(i for i in dlg.scene.items() if isinstance(i, BoardTextItem))
        assert titem.entry_id == te["id"] and titem.toPlainText() == "Titre"
        titem.setPlainText("Acte II")
        QApplication.processEvents()
        assert board_core.get_text(win.project.data, te["id"])["text"] == "Acte II"
        titem.setPos(300, 250)
        assert board_core.get_text(win.project.data, te["id"])["x"] == 300
        dlg.scene.clearSelection()
        titem.setSelected(True)
        dlg._delete_selected()
        assert win.project.list_board_texts() == []
        dlg.close()

    print("smoke OK")


if __name__ == "__main__":
    run()
