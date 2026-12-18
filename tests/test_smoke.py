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
from cocoon.core.manuscript import apply_uniform_format, build_manuscript, iter_blocks, iter_nodes
from cocoon.core.project import Project
from cocoon.ui.main_window import EDITOR_SHEET_PADDING, MainWindow
from cocoon.ui.tree_widget import ROLE_ID, ROLE_TYPE

EM_DASH = "\u2014"


def run() -> None:
    """Test de bout en bout offscreen : projet, nodes, wiki (rich text), backups, sauvegardes, exports, et features v1
    (noyau : éditeur, wiki, backups, exports, stats, thèmes, focus, glossaire/correcteur). Les thèmes recherche / board / personnages / autocomplétion / UI divers sont dans test_search.py, test_board.py, test_characters.py, test_autocomplete.py, test_ui_misc.py."""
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

        # action « nettoyer » (clic droit) : les lignes vides sont retirées complètement
        win.editor.setPlainText("a\n\n\nb\n\nc")
        win.editor.clean_document()
        assert win.editor.toPlainText() == "a\nb\nc"

        # formatage par node : le format courant de l'éditeur suit le document ouvert (pas celui du node précédent)
        nA = project.add_node(title="Police A")
        storage.write_document(root, nA["id"], '<p><span style="font-family: Garamond;">A</span></p>')
        win._on_tree_clicked(win._find_item(nA["id"]), 0)
        assert "Garamond" in win.editor.currentCharFormat().font().family()
        win._on_tree_clicked(win._find_item(n2["id"]), 0)
        assert "Garamond" not in win.editor.currentCharFormat().font().family()
        project.move_to_trash(nA["id"])
        project.empty_trash()
        project.force_save()

        # ajout d'un node au-dessus / en-dessous : position persistée parmi les enfants
        root_id = win.project.ensure_root()["id"]
        n_above = win.project.add_node(root_id, "Avant", before_id=n2["id"])
        n_below = win.project.add_node(root_id, "Après", after_id=n2["id"])
        titles = [c["title"] for c in Project.open(root).find(root_id)["children"]]
        assert titles.index("Avant") < titles.index("Chapitre 2") < titles.index("Après"), titles
        win.project.move_to_trash(n_above["id"])
        win.project.move_to_trash(n_below["id"])
        win.project.empty_trash()
        win.project.force_save()

        # renommage inline (double-clic sur le node) : persisté, titre vide annulé
        item_n1 = win._find_item(n1["id"])
        win._on_tree_double_clicked(item_n1, 0)
        assert win._inline_edit_id == n1["id"]
        item_n1.setText(0, "Chapitre 1 renommé")
        assert Project.open(root).find(n1["id"])["title"] == "Chapitre 1 renommé"
        win._inline_edit_id = n1["id"]
        win._inline_edit_old = "Chapitre 1 renommé"
        item_n1.setText(0, "   ")
        assert item_n1.text(0) == "Chapitre 1 renommé"  # vide -> restauré
        assert Project.open(root).find(n1["id"])["title"] == "Chapitre 1 renommé"
        win.project.rename(n1["id"], "Chapitre 1")
        win.project.force_save()

        # Ctrl+S (save_all) sauvegarde immédiatement le document courant, même avec le debounce auto en cours
        win._on_tree_clicked(win._find_item(n2["id"]), 0)
        QTest.keyClicks(win.editor, "TEXTE_NON_SAUVE")
        win.save_all()
        assert "TEXTE_NON_SAUVE" in Project.open(root).load_document(n2["id"])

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

        w1 = win.project.add_vracnode(title="Noms")
        w2 = win.project.add_vracnode(w1["id"], "Aeliana")
        win.project.set_vracnode_content(w2["id"], "elfe")
        win._reload_vrac(reveal_id=w2["id"])
        assert win.side.vrac_tree.topLevelItemCount() == 2
        vrac_root_item = win.side.vrac_tree.topLevelItem(0)
        assert vrac_root_item.text(0) == "Wiki"
        assert vrac_root_item.childCount() == 1
        win._on_vrac_clicked(vrac_root_item.child(0).child(0), 0)
        assert win.current_vrac == w2["id"]
        assert win.side.vrac_edit.toPlainText() == "elfe"
        from PySide6.QtGui import QTextCursor as _QTC

        win.side.vrac_edit.moveCursor(_QTC.MoveOperation.End)
        QTest.keyClicks(win.side.vrac_edit, "!")
        w_content = win.project.get_vracnode(w2["id"])["content"]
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

        win.project.move_vracnode_to_trash(w2["id"])
        win._reload_vrac()
        assert win.side.vrac_tree.topLevelItemCount() == 2
        wtrash = win.side.vrac_tree.topLevelItem(1)
        assert wtrash.data(0, ROLE_TYPE) == "trash"
        assert wtrash.childCount() == 1
        w3 = win.project.add_vracnode(title="Supp")
        win.project.move_vracnode_to_trash(w3["id"])
        assert win.project.get_vracnode(w3["id"]) is None
        assert len(win.project.data["wiki_trash"]) == 2
        win.project.empty_vrac_trash()
        win._reload_vrac()
        assert win.side.vrac_tree.topLevelItemCount() == 2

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
        wroot = win.project.vrac_root_node()
        assert wroot is not None and wroot["title"] == "Wiki"
        assert win.project.move_vracnode_to_trash(wroot["id"]) is None
        assert win.project.vrac_root_node()["id"] == wroot["id"]
        wnew = win.project.add_vracnode(title="PageTest")
        assert wroot["children"][-1]["id"] == wnew["id"]

        nodes_before = len(list(iter_nodes(win.project.data["tree"])))
        vrac_before = (len(win.project.data["wiki"]), len(win.project.data["wiki_trash"]))
        for bad in ("", "   ", "\t\n "):
            with patch.object(QInputDialog, "getText", return_value=(bad, True)):
                win._ask_add_node(None)
                win._ask_add_vracnode(None)
        with patch.object(QInputDialog, "getText", return_value=("Annulé", False)):
            win._ask_add_node(None)
            win._ask_add_vracnode(None)
        assert len(list(iter_nodes(win.project.data["tree"]))) == nodes_before
        assert (len(win.project.data["wiki"]), len(win.project.data["wiki_trash"])) == vrac_before

        # un node ajouté via le dialogue est sélectionné par défaut ET ouvert (éditeur + notes)
        with patch.object(QInputDialog, "getText", return_value=("Nouveau", True)):
            win._ask_add_node(None)
        new_node_id = win.project.data["tree"][-1]["id"]
        assert win.project.find(new_node_id)["title"] == "Nouveau"
        assert win.tree.currentItem() is not None and win.tree.currentItem().data(0, ROLE_ID) == new_node_id
        assert win.current_doc_id == new_node_id
        assert win.side.current_doc_id == new_node_id  # panneau Notes lié au nouveau node

        assert win.project.add_node(title="") is None
        assert win.project.add_node(title="   ") is None
        assert win.project.add_vracnode(title="") is None
        assert win.project.add_vracnode(title=" \t ") is None
        assert win.project.wrap_in_parent([n1["id"]], "") is None
        win.project.rename(n1["id"], "   ")
        assert win.project.find(n1["id"])["title"] == "Chapitre 1"
        win.project.rename_vracnode(w1["id"], "")
        assert win.project.get_vracnode(w1["id"])["title"] == "Noms"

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

        from PySide6.QtGui import QTextCursor

        ms_space = build_manuscript(reloaded2, delimiter={"type": "space", "count": 5})
        assert [b.text() for b in iter_blocks(ms_space)][0] == " " * 5
        ms_none = build_manuscript(reloaded2, delimiter={"type": "none"})
        assert all(b.blockFormat().headingLevel() == 0 for b in iter_blocks(ms_none))
        ms_custom = build_manuscript(
            reloaded2,
            delimiter={"type": "custom", "text": "***", "space_before": True, "space_after": False},
        )
        assert [b.text() for b in iter_blocks(ms_custom)][0] == " ***"
        ms_title = build_manuscript(reloaded2, delimiter={"type": "title"})
        assert ms_title.begin().blockFormat().headingLevel() == 1
        apply_uniform_format(ms_title, family="Courier New", point_size=14.0, alignment=Qt.AlignmentFlag.AlignHCenter)
        for block in iter_blocks(ms_title):
            assert block.blockFormat().alignment() & Qt.AlignmentFlag.AlignHCenter
            cursor = QTextCursor(block)
            cursor.setPosition(block.position())
            cursor.setPosition(block.position() + block.length() - 1, QTextCursor.MoveMode.KeepAnchor)
            assert cursor.charFormat().font().family() == "Courier New"
            assert cursor.charFormat().font().pointSizeF() == 14.0

        from cocoon.ui.export_dialog import ExportDialog

        dlg = ExportDialog()
        assert dlg.selected_format() == "odt"
        assert dlg.delimiter() == {"type": "title"}
        assert dlg.uniform_options() is None
        assert not dlg.space_spin.isEnabled() and not dlg.custom_edit.isEnabled()
        dlg.delimiter_box.setCurrentIndex(1)
        assert dlg.delimiter() == {"type": "space", "count": 3}
        assert dlg.space_spin.isEnabled() and not dlg.custom_edit.isEnabled()
        dlg.delimiter_box.setCurrentIndex(2)
        dlg.custom_edit.setText("* * *")
        dlg.space_after_check.setChecked(False)
        assert dlg.delimiter() == {"type": "custom", "text": "* * *", "space_before": True, "space_after": False}
        assert dlg.custom_edit.isEnabled() and not dlg.space_spin.isEnabled()
        dlg.delimiter_box.setCurrentIndex(3)
        assert dlg.delimiter() == {"type": "none"}
        dlg.format_box.setCurrentIndex(1)
        assert dlg.selected_format() == "pdf"
        dlg.uniform_check.setChecked(True)
        uniform = dlg.uniform_options()
        assert uniform is not None and uniform["alignment"] == Qt.AlignmentFlag.AlignLeft
        dlg.align_box.setCurrentIndex(1)
        assert dlg.uniform_options()["alignment"] == Qt.AlignmentFlag.AlignHCenter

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

        # backups auto : marqués « auto », label « Auto — … », déclenchés toutes les N sauvegardes, rotation au max
        assert backup_mod.maybe_auto_backup(root, 1, 2, 5) is None
        auto1 = backup_mod.maybe_auto_backup(root, 2, 2, 5)
        assert auto1 is not None and auto1.get("auto") is True and auto1["label"].startswith("Auto")
        assert backup_mod.maybe_auto_backup(root, 3, 2, 5) is None
        manual = backup_mod.create_backup(root, "manuel")
        assert manual.get("auto") is None
        for count in (4, 6, 8, 10, 12):  # 6 backups auto au total avec max=5
            backup_mod.maybe_auto_backup(root, count, 2, 5)
        autos = backup_mod.list_auto_backups(root)
        assert len(autos) == 5  # rotation : le 6e auto a supprimé le plus vieux
        assert auto1["id"] not in {a["id"] for a in autos}
        assert backup_mod.list_backups(root)[0].get("auto") is True  # le plus récent d'abord
        remaining = {e["id"] for e in backup_mod.list_backups(root)}
        assert manual["id"] in remaining  # le backup manuel n'est JAMAIS supprimé par la rotation
        assert not (backup_mod.backups_dir(root) / auto1["id"]).exists()
        # réglages persistés du projet
        reloaded4 = Project.open(root)
        assert reloaded4.get_auto_backup_every() == 0 and reloaded4.get_auto_backup_max() == 5
        reloaded4.set_auto_backup_every(3)
        reloaded4.set_auto_backup_max(2)
        assert Project.open(root).get_auto_backup_every() == 3
        assert Project.open(root).get_auto_backup_max() == 2
        assert reloaded4.next_save_count() == 1 and reloaded4.next_save_count() == 2

        # régression : le réglage auto écrit via le dialogue (objet Project) doit survivre à un save ultérieur
        from cocoon.ui.backup_dialog import BackupDialog

        dlg_bak = BackupDialog(root, project=reloaded4)
        assert dlg_bak.auto_check.isChecked() and dlg_bak.every_spin.value() == 3
        dlg_bak.every_spin.setValue(4)
        dlg_bak.max_spin.setValue(2)
        reloaded4.force_save()  # save_all écrirait depuis la mémoire : le réglage ne doit pas disparaître
        assert Project.open(root).get_auto_backup_every() == 4
        assert Project.open(root).get_auto_backup_max() == 2
        dlg_bak2 = BackupDialog(root, project=Project.open(root))
        assert dlg_bak2.auto_check.isChecked() and dlg_bak2.every_spin.value() == 4

        # labels du menu contextuel des nodes : assez courts pour être affichés en entier
        from cocoon.ui.main_window import _menu_label

        for key in ("add_node", "add_child_node", "add_node_above", "add_node_below", "wrap_selection", "sticker_menu", "manage_stickers", "no_sticker", "rename", "delete"):
            assert len(tr(key)) <= 35, (key, tr(key))
        assert _menu_label("court") == "court"
        long_label = "x" * 100
        assert len(_menu_label(long_label)) == 40 and _menu_label(long_label).endswith("…")

        # le backup contient TOUT le cocon : project.json, documents/, board/ (canvas), user.dic, stats/…
        from pathlib import Path as _Path
        (_Path(root) / "board").mkdir(exist_ok=True)
        (_Path(root) / "board" / "img1.png").write_bytes(b"PNG")
        (_Path(root) / "user.dic").write_text("motperso\n", encoding="utf-8")
        e_full = backup_mod.create_backup(root, "complet")
        bdir = backup_mod.backups_dir(root) / e_full["id"]
        assert (bdir / "project.json").exists() and (bdir / "documents").exists()
        assert (bdir / "board" / "img1.png").exists()
        assert (bdir / "user.dic").read_text(encoding="utf-8") == "motperso\n"
        assert not (bdir / "backups").exists()  # pas de backups imbriqués
        backup_mod.delete_backup(root, e_full["id"])
        (_Path(root) / "board" / "img1.png").unlink()
        (_Path(root) / "board").rmdir()
        (_Path(root) / "user.dic").unlink()

        # mode manuel : la sauvegarde explicite (save_all) persiste project.json, nouveaux nodes compris
        win._set_save_mode("manual")
        node_manual = win.project.add_node(title="Node manuel")
        assert node_manual is not None
        win.save_all()
        assert Project.open(root).find(node_manual["id"]) is not None
        win.close_project()
        assert Project.open(root).find(node_manual["id"]) is not None
        p_clean = Project.open(root)
        p_clean.move_to_trash(node_manual["id"])
        p_clean.empty_trash()
        p_clean.force_save()
        assert Project.open(root).find(node_manual["id"]) is None
        win.open_project(root)
        win._set_save_mode("auto")

        from PySide6.QtGui import QCloseEvent

        (_Path(root) / "user.dic").write_text("motbackup\n", encoding="utf-8")
        (_Path(root) / "board").mkdir(exist_ok=True)
        (_Path(root) / "board" / "b1.png").write_bytes(b"PNG")
        e3 = backup_mod.create_backup(root, "freeze1")
        p_ren = Project.open(root)
        p_ren.rename(n1["id"], "Renommé après freeze")
        assert Project.open(root).find(n1["id"])["title"] == "Renommé après freeze"

        winB = MainWindow()
        winB.show()
        assert winB.open_project(root, from_backup=True, backup_id=e3["id"]) is True
        assert winB.project.find(n1["id"])["title"] == "Chapitre 1"
        # le backup rechargé lit ses propres données (user.dic, board/) via effective_root
        assert winB.project.effective_root() == backup_mod.backup_dir_path(root, e3["id"])
        assert winB.project.user_dic_path().exists()
        assert "motbackup" in winB.project.load_user_words()
        assert (winB.project.effective_root() / "board" / "b1.png").exists()
        (_Path(root) / "user.dic").unlink(missing_ok=True)
        (_Path(root) / "board" / "b1.png").unlink(missing_ok=True)
        (_Path(root) / "board").rmdir()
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
        # backup ouvert mais non sauvegardé : quitter propose Sauvegarder/Ignorer/Annuler
        winGB = MainWindow()
        winGB.show()
        assert winGB.open_project(root, from_backup=True, backup_id=eb["id"]) is True
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel) as q_cancel:
            winGB._go_home()
        assert q_cancel.call_count == 1 and winGB.project is not None  # Annuler = reste ouvert
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Discard) as q_disc:
            winGB._go_home()
        assert q_disc.call_count == 1 and winGB.project is None  # Ignorer = ferme, sans popup d'override
        # « Sauvegarder » depuis un backup non sauvegardé -> la double popup de confirmation d'override intervient
        winGB2 = MainWindow()
        winGB2.show()
        assert winGB2.open_project(root, from_backup=True, backup_id=eb["id"]) is True
        with patch.object(
            QMessageBox, "question", side_effect=[QMessageBox.StandardButton.Save, QMessageBox.StandardButton.No]
        ) as q_save:
            winGB2._go_home()
        assert q_save.call_count == 2 and winGB2.project is None  # save_changes_q + backup_save_warn (Non = rien d'écrit)
        # idem à la fermeture de l'UI
        winGB3 = MainWindow()
        winGB3.show()
        assert winGB3.open_project(root, from_backup=True, backup_id=eb["id"]) is True
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Discard) as q_close:
            winGB3.closeEvent(QCloseEvent())
        assert q_close.call_count == 1
        backup_mod.delete_backup(root, eb["id"])

        # la double popup de confirmation d'override a « Non » comme bouton par défaut (Entrée = ne pas écraser)
        eb2 = backup_mod.create_backup(root, "defaultno")
        winGD = MainWindow()
        winGD.show()
        assert winGD.open_project(root, from_backup=True, backup_id=eb2["id"]) is True
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No) as q_def:
            winGD.save_all()
        assert q_def.call_count >= 1
        for call in q_def.call_args_list:
            assert call.args[4] == QMessageBox.StandardButton.No if len(call.args) > 4 else call.kwargs.get("defaultButton") == QMessageBox.StandardButton.No
        backup_mod.delete_backup(root, eb2["id"])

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
        # total du projet en cache + recalculé en debounce (évite de relire tous les documents à chaque frappe)
        assert win._status_timer.isSingleShot()
        win._total_stale = True
        win._refresh_debounced_status()
        assert win._total_words == win.project.total_stats()["words"]
        assert win._total_stale is False

        assert win.warmth_slider.maximum() == 40
        # feuille : marge 28 px via viewport margins (le padding QSS insettrait la scrollbar) ;
        # la scrollbar verticale reste donc au bord droit de la feuille, à droite de la marge
        assert win.editor.parentWidget() is win.editor_container
        assert "padding" not in win.editor.styleSheet()
        v_margins = win.editor.viewportMargins()
        assert v_margins.left() == EDITOR_SHEET_PADDING and v_margins.right() == EDITOR_SHEET_PADDING
        w_margins = win.warmth_bar.layout().contentsMargins()
        assert w_margins.left() == 6 and w_margins.right() == 6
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

        win._on_vrac_clicked(win.side.vrac_tree.topLevelItem(0), 0)
        win.side.vrac_edit.setPlainText("note wiki")
        wcur = win.side.vrac_edit.textCursor()
        wcur.select(QTextCursor.SelectionType.Document)
        win.side.vrac_edit.setTextCursor(wcur)
        win.side.vrac_format_bar._toggle_italic(True)
        assert "italic" in win.side.vrac_edit.toHtml()

        win.project.set_vracnode_content(w1["id"], "<p>note <b>riche</b></p>")
        win._on_vrac_order_changed()
        assert win.project.get_vracnode(w1["id"])["content"] == "<p>note <b>riche</b></p>"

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
        assert QApplication.instance().palette().color(QPalette.ColorRole.Window) == QColor("#3d4f3a")
        assert "#a9bfa2" in stylesheet_for("forest")
        ocean_qss = (RESOURCES_DIR / "styles" / "ocean.qss").read_text(encoding="utf-8")
        assert "QMenuBar { background-color: #2b4a66; color: #e4eef7; }" in ocean_qss
        assert "QMenu::item { color: #e4eef7; }" in ocean_qss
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
        assert not winE.side.vrac_edit.isEnabled() and not winE.side.vrac_format_bar.isEnabled()
        assert winE.side.vrac_format_bar.isHidden()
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
        assert not winE.side.vrac_edit.isEnabled() and winE.side.vrac_format_bar.isHidden()
        winE._on_vrac_clicked(winE.side.vrac_tree.topLevelItem(0), 0)
        assert winE.side.vrac_edit.isEnabled() and winE.side.vrac_format_bar.isEnabled()
        assert not winE.side.vrac_format_bar.isHidden()
        winE.project.move_vracnode_to_trash(winE.current_vrac)
        winE.current_vrac = None
        winE._sync_editors_enabled()
        assert not winE.side.vrac_edit.isEnabled() and winE.side.vrac_format_bar.isHidden()

        with tempfile.TemporaryDirectory() as rootE:
            pE = Project.create(rootE, "Vide", "fr")
            winV = MainWindow()
            winV.show()
            assert winV.open_project(rootE) is True
            assert winV.statusBar().isVisible()
            assert not winV.editor.isEnabled() and not winV.format_bar.isEnabled()
            assert not winV.side.vrac_edit.isEnabled()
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
        assert winE.side.vrac_format_bar.with_paragraph is False
        assert winE.side.vrac_format_bar.para_btn is None
        assert winE.side.vrac_format_bar._align_actions == {}
        assert winE.side.vrac_format_bar.btn_bold is not None

        fb = winE.format_bar.font_box
        assert fb.isEditable()
        assert "QAbstractItemView { font-size: 9pt; }" in fb.styleSheet()  # aperçus de polices réduits dans la liste
        comp = fb.completer()
        assert comp is not None
        assert comp.filterMode() == Qt.MatchFlag.MatchContains
        assert comp.caseSensitivity() == Qt.CaseSensitivity.CaseInsensitive
        assert "Times New Roman" in comp.model().stringList() or len(comp.model().stringList()) > 0
        assert "QLineEdit { font-size: 9pt; }" in fb.styleSheet()  # nom de police dans le champ de recherche réduit

        # police choisie SANS sélection -> appliquée au document entier et conservée au rechargement
        from PySide6.QtGui import QFont as _QFont
        winE._on_tree_clicked(winE._find_item(n2["id"]), 0)
        winE.editor.setPlainText("texte en police choisie")
        winE.editor.textCursor().setPosition(0)  # pas de sélection
        winE.format_bar._apply_font(_QFont("Garamond"))
        assert "Garamond" in winE.editor.toHtml()
        winE._save_current_document()
        assert "Garamond" in Project.open(root).load_document(n2["id"])

        sp = winE.side
        assert not sp.vrac_tree.isHidden() and sp.vrac_toggle.text() == "◂"
        sp.toggle_vrac_tree()
        assert sp.vrac_tree.isHidden() and sp.vrac_toggle.text() == "▸"
        sp.toggle_vrac_tree()
        assert not sp.vrac_tree.isHidden() and sp.vrac_toggle.text() == "◂"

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

        wnew = winE.project.add_vracnode(title="Wikinode test")
        winE._reload_vrac()
        winE._on_vrac_clicked(winE.side.vrac_tree.find_item(wnew["id"]), 0)
        assert winE.current_vrac == wnew["id"] and not winE.side.vrac_format_bar.isHidden()
        winE.side.vrac_tree.clearSelection()
        winE._on_vrac_selection_changed()
        assert winE.current_vrac is None and winE.side.vrac_format_bar.isHidden()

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
        # chemin UI async : le menu s'ouvre sans attendre spylls, le cache se remplit en arrière-plan
        from cocoon.core.spell import normalize_word_for_suggest
        assert normalize_word_for_suggest("s'éffraient") == "effraient"
        assert normalize_word_for_suggest("Maison") == "maison"
        winS.editor.setPlainText("houze bleue")
        _c2 = winS.editor.textCursor()
        _c2.setPosition(2)
        winS.editor.setTextCursor(_c2)
        menu_async = winS._build_editor_context_menu(winS.editor.cursorRect(_c2).center(), async_suggestions=True)
        assert tr("spell_add_dict") in [a.text() for a in menu_async.actions()]
        for _ in range(100):
            if "houze" in winS._suggest_cache:
                break
            QTest.qWait(50)
        assert "houze" in winS._suggest_cache  # rempli en arrière-plan, sans bloquer
        menu_sync = winS._build_editor_context_menu(winS.editor.cursorRect(_c2).center())
        texts_sync = [a.text() for a in menu_sync.actions()]
        assert all(s in texts_sync for s in winS._suggest_cache["houze"])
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

        view_menu3 = next(a.menu() for a in winE.menuBar().actions() if a.text() == tr("menu_view"))
        assert winE.action_autocomplete in view_menu3.actions() and winE.action_autocomplete.isCheckable()
        assert tr("tab_glossary") in [winE.side.tabs.tabText(i) for i in range(winE.side.tabs.count())]
        assert tr("tab_wiki") in [winE.side.tabs.tabText(i) for i in range(winE.side.tabs.count())]
        assert winE.side.tabs.count() == 3  # Wiki, Glossaire, Chat IA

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
        wX = pX.add_vracnode(title="Lore")
        pX.add_vracnode(wX["id"], "Magie")
        winX.close_project()
        assert winX.open_project(pX.root) is True
        assert winX.tree.topLevelItem(0).isExpanded()
        assert winX.side.vrac_tree.topLevelItem(0).isExpanded()
        winX.close_project()

        
        # --- nettoyage du texte collé selon les réglages éditeur ---
        from cocoon.core.manuscript import clean_text_for_editor
        raw = "Para un.  \n\n\n\nPara deux.  \n"
        assert clean_text_for_editor(raw, enter_indent=True) == "Para un.\n\n\tPara deux.\n"
        assert clean_text_for_editor(raw, enter_indent=False) == "Para un.\n\nPara deux.\n"

        # --- glossaire v2 : entrées {'term', 'description'}, termes multi-mots, migration de l'ancien format ---
        tmpG = tempfile.TemporaryDirectory()
        rootG = tmpG.name
        pG = Project.create(rootG, "GlossaireV2", "fr")
        pG.data["glossary"] = ["Aeliana", "Tour Sombre"]  # ancien format (liste de chaînes)
        assert pG.get_glossary() == ["Aeliana", "Tour Sombre"]
        entries = pG.get_glossary_entries()
        assert [e["term"] for e in entries] == ["Aeliana", "Tour Sombre"]
        assert all(e["description"] == "" for e in entries)
        assert pG.add_glossary_word("L'épée de cristal", "Artefact légendaire") is True
        assert pG.add_glossary_word("aeliana") is False  # doublon insensible à la casse
        assert pG.set_glossary_description("Tour Sombre", "Forteresse du nord") is True
        assert pG.set_glossary_description("Inconnu", "x") is False
        entries2 = Project.open(rootG).get_glossary_entries()
        assert [e["term"] for e in entries2] == ["Aeliana", "L'épée de cristal", "Tour Sombre"]
        descs = {e["term"]: e["description"] for e in entries2}
        assert descs["L'épée de cristal"] == "Artefact légendaire"
        assert descs["Tour Sombre"] == "Forteresse du nord"
        assert descs["Aeliana"] == ""
        raw_glossary = storage.load_project(rootG)["glossary"]  # forme normalisée persistée sur le disque
        assert all(isinstance(e, dict) and set(e) == {"term", "description"} for e in raw_glossary)

        winG = MainWindow()
        winG.show()
        assert winG.open_project(rootG) is True
        assert winG.side.words_list.count() == 3
        assert not winG.side.words_description.isEnabled()  # aucun terme sélectionné → champ grisé
        winG.side.words_list.setCurrentRow(2)  # « Tour Sombre » (tri insensible à la casse)
        assert winG.side.words_description.isEnabled()
        assert winG.side.words_description.toPlainText() == "Forteresse du nord"
        winG.side.words_description.setPlainText("Forteresse du nord, assiégée")  # édition → signal → persistance
        assert {e["term"]: e["description"] for e in Project.open(rootG).get_glossary_entries()}["Tour Sombre"] == "Forteresse du nord, assiégée"
        winG.side.words_edit.setText("Givre")
        winG.side.words_add_btn.click()
        assert "Givre" in Project.open(rootG).get_glossary()
        winG._on_word_remove("Givre")
        assert "Givre" not in Project.open(rootG).get_glossary()
        winG.side.words_list.setCurrentRow(-1)  # plus de sélection → champ grisé
        assert not winG.side.words_description.isEnabled()
        winG.close_project()
        tmpG.cleanup()

        # --- tooltip glossaire dans l'éditeur (survol, priorité commentaire > glossaire) + menus non tronqués ---
        from PySide6.QtCore import QEvent as _QEvT, QPointF as _QPF
        from PySide6.QtGui import QMouseEvent as _QME

        def _hover(win, pos):
            cur = win.editor.textCursor()
            cur.setPosition(pos)
            rect = win.editor.cursorRect(cur)
            ev = _QME(_QEvT.Type.MouseMove, _QPF(rect.center()), _QPF(rect.center()),
                      Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
            win.editor.eventFilter(win.editor.viewport(), ev)

        tmpT = tempfile.TemporaryDirectory()
        rootT = tmpT.name
        pT = Project.create(rootT, "Tooltip", "fr")
        t1 = pT.add_node(title="Chapitre 1")
        pT.add_glossary_word("un lapin", "Petit mammifère aux longues oreilles")
        winT = MainWindow()
        winT.show()
        assert winT.open_project(rootT) is True
        winT._on_tree_clicked(winT._find_item(t1["id"]), 0)
        winT.editor.setPlainText("Le un lapin mange une carotte")
        # survol de « lapin » (index 8) : tooltip glossaire après le délai anti-clignotement
        _hover(winT, 8)
        QTest.qWait(500)
        tip = winT.editor._comment_tip
        assert tip is not None and tip.isVisible()
        assert "<b>un lapin</b> :" in tip.text() and "Petit mammifère" in tip.text()  # terme en gras, « : », description dessous
        # survol de « carotte » (hors glossaire) : aucun tooltip
        _hover(winT, 25)
        QTest.qWait(500)
        assert not tip.isVisible()
        # termes du glossaire colorés en bleu dans l'éditeur (tapés ou autocomplétés)
        from cocoon.ui.glossary_highlighter import GLOSSARY_COLOR
        winT.editor.setPlainText("Le un lapin mange une carotte")
        winT.glossary_highlighter.rehighlight()
        blue = [fr for fr in winT.editor.document().firstBlock().layout().formats()
                if fr.format.foreground().color() == GLOSSARY_COLOR]
        assert any(fr.start == 3 and fr.length == 8 for fr in blue)  # « un lapin » en bleu
        assert not any(fr.start <= 25 < fr.start + fr.length for fr in blue)  # « carotte » reste noir
        # zone commentée sur « un lapin » : tooltip = commentaire, puis définition du glossaire juste en dessous
        pT.set_comments(t1["id"], [{"id": "c1", "start": 3, "end": 12, "text": "note lapin", "color": "yellow"}])
        winT.editor.set_comments(pT.list_comments(t1["id"]))
        _hover(winT, 8)
        assert tip.isVisible() and "note lapin" in tip.text()
        assert "<b>un lapin</b> :" in tip.text() and "Petit mammifère" in tip.text()
        # frappe = le tooltip disparaît
        QTest.keyClick(winT.editor, Qt.Key.Key_A)
        assert not tip.isVisible()
        # libellés des menus contextuels raccourcis + menu élargi à la longueur des titres (rien de coupé)
        assert len(tr("editor_clean")) <= 25 and len(tr("wrap_selection")) <= 25
        menu = winT._build_editor_context_menu(winT.editor.rect().center())
        fm = menu.fontMetrics()
        longest = max((fm.horizontalAdvance(a.text()) for a in menu.actions() if not a.isSeparator()), default=0)
        assert menu.minimumWidth() >= longest  # largeur minimale adaptée au plus long libellé
        winT.close_project()
        tmpT.cleanup()

        # --- Phase 3 : export du glossaire en document dictionnaire (PDF/ODT/DOCX) ---
        from cocoon.core.exporters import build_glossary_document
        from cocoon.core.manuscript import block_runs
        tmpE = tempfile.TemporaryDirectory()
        rootE = tmpE.name
        pE = Project.create(rootE, "ExportG", "fr")
        nE = pE.add_node(title="Chapitre 1")
        pE.add_glossary_word("un lapin", "Petit mammifère aux longues oreilles")
        pE.add_glossary_word("Aeliana")  # sans description : vedette seule
        gdoc = build_glossary_document(pE.get_glossary_entries())
        blocks = list(iter_blocks(gdoc))
        assert blocks[0].text() == tr("tab_glossary") and blocks[0].blockFormat().headingLevel() == 1
        # liste des définitions : seuls les termes AVEC description (« un lapin »), terme en gras
        assert blocks[1].text() == "un lapin : Petit mammifère aux longues oreilles"
        runs_l = block_runs(blocks[1])
        assert runs_l[0][0] == "un lapin" and runs_l[0][1].font().bold()
        assert runs_l[1][0] == " : Petit mammifère aux longues oreilles" and not runs_l[1][1].font().bold()
        # « Aeliana » (sans description) n'est PAS dans la liste des définitions
        assert all("Aeliana" not in b.text() for b in blocks[1:3])
        # séparation d'une ligne vide, puis section « sans définition » à part
        assert blocks[2].text() == ""
        assert blocks[3].text() == tr("glossary_no_description_title")
        assert blocks[3].blockFormat().headingLevel() == 2
        assert blocks[4].text() == "• Aeliana"

        winE2 = MainWindow()
        winE2.show()
        assert winE2.open_project(rootE) is True
        winE2._on_tree_clicked(winE2._find_item(nE["id"]), 0)
        export_menu = next(a.menu() for a in winE2.menuBar().actions() if a.text() == tr("menu_export"))
        assert any(a.text() == tr("menu_export_glossary") for a in export_menu.actions())
        for kind, label, out_name, check in (
            ("odt", "ODT", "glossaire.odt", lambda p: "un lapin" in zipfile.ZipFile(p).read("content.xml").decode("utf-8")),
            ("pdf", "PDF", "glossaire.pdf", lambda p: open(p, "rb").read(5) == b"%PDF-"),
            ("docx", "DOCX", "glossaire.docx", lambda p: "un lapin" in zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")),
        ):
            out = os.path.join(rootE, out_name)
            with patch.object(QInputDialog, "getItem", return_value=(label, True)), \
                 patch.object(QFileDialog, "getSaveFileName", return_value=(out, "")), \
                 patch.object(QMessageBox, "information", return_value=None):
                winE2.export_glossary()
            assert os.path.exists(out) and check(out), kind
        winE2.close_project()
        tmpE.cleanup()
        # --- fix plein écran : Échap quitte le mode concentration mais conserve le plein écran si la fenêtre y était ---
        tmpF = tempfile.TemporaryDirectory()
        winF = MainWindow()
        winF.show()
        pF = Project.create(tmpF.name, "Focus", "fr")
        assert winF.open_project(pF.root) is True
        winF.showFullScreen()
        assert winF.isFullScreen()
        winF._enter_focus()
        assert winF._focus_mode and winF.isFullScreen()
        winF._exit_focus_if_active()  # Échap en mode concentration
        assert not winF._focus_mode and winF.isFullScreen()  # plein écran conservé
        winF.showNormal()  # la fenêtre quitte le plein écran AVANT le mode concentration
        assert not winF.isFullScreen()
        winF._enter_focus()
        winF._exit_focus_if_active()
        assert not winF._focus_mode and not winF.isFullScreen()  # cas normal : retour fenêtré
        winF.close_project()
        tmpF.cleanup()

        # --- manuel utilisateur embarqué, accessible depuis le menu Aide (F1) ---
        from cocoon.ui.help_dialog import HelpDialog, guide_path, markdown_to_html
        assert guide_path().exists()
        winH = MainWindow()
        winH.show()
        help_menu = next(a.menu() for a in winH.menuBar().actions() if a.text() == tr("menu_help"))
        guide_actions = [a for a in help_menu.actions() if a.text() == tr("help_guide")]
        assert len(guide_actions) == 1 and guide_actions[0].shortcut().toString() == "F1"
        with patch.object(HelpDialog, "exec", lambda self: 1):
            winH.open_help()
        dlg = HelpDialog(winH)
        text = dlg.browser.toPlainText()
        assert "Manuel" in text and ("Glossaire" in text or "Glossary" in text) and "F11" in text
        md = "# Titre\n\n- un\n- deux\n\n**gras** et `code`\n"
        out = markdown_to_html(md)
        assert "<h1>Titre</h1>" in out and "<li>un</li>" in out and "<b>gras</b>" in out and "<code>code</code>" in out

        # --- les exports ajoutent l'extension du format si le chemin saisi ne l'a pas ---
        from cocoon.ui.main_window import _with_export_extension
        assert _with_export_extension("/tmp/glossaire", "odt") == "/tmp/glossaire.odt"
        assert _with_export_extension("/tmp/glossaire.ODT", "odt") == "/tmp/glossaire.ODT"
        assert _with_export_extension("/tmp/manuscrit.pdf", "pdf") == "/tmp/manuscrit.pdf"
        tmpX = tempfile.TemporaryDirectory()
        rootX = tmpX.name
        pX2 = Project.create(rootX, "Ext", "fr")
        nX = pX2.add_node(title="Chapitre 1")
        pX2.add_glossary_word("un lapin", "desc")
        winX2 = MainWindow()
        winX2.show()
        assert winX2.open_project(rootX) is True
        winX2._on_tree_clicked(winX2._find_item(nX["id"]), 0)
        out_noext = os.path.join(rootX, "glossaire")  # sans extension
        with patch.object(QInputDialog, "getItem", return_value=("ODT", True)), \
             patch.object(QFileDialog, "getSaveFileName", return_value=(out_noext, "")), \
             patch.object(QMessageBox, "information", return_value=None):
            winX2.export_glossary()
        assert os.path.exists(out_noext + ".odt") and not os.path.exists(out_noext)
        winX2.close_project()
        tmpX.cleanup()

        # --- Phase 4 : chat IA (Mistral) — onglet grisé sans clé, clé hors cocon, historique éphémère ---
        import json as _json
        from pathlib import Path as _Path
        from cocoon.core import aichat
        tmpA = tempfile.TemporaryDirectory()
        rootA = tmpA.name
        Project.create(rootA, "Chat", "fr")
        with patch.object(aichat, "_keys_file", return_value=_Path(rootA + "-home") / "keys.json"):
            aichat.save_credentials(rootA, "sk-test", "mistral-small-latest")
            creds = aichat.load_credentials(rootA)
        assert creds["api_key"] == "sk-test" and creds["model"] == "mistral-small-latest"
        assert "sk-test" not in (_Path(rootA) / "project.json").read_text(encoding="utf-8")  # jamais dans le cocon

        class _FakeResp:
            def __init__(self, payload):
                self.payload = payload
            def read(self):
                return _json.dumps(self.payload).encode()
            def __enter__(self):
                return self
            def __exit__(self, *a):
                return False
        with patch("urllib.request.urlopen", return_value=_FakeResp({"choices": [{"message": {"content": "Bonjour !"}}]})):
            assert aichat.chat("sk-test", "mistral-small-latest", [{"role": "user", "content": "salut"}]) == "Bonjour !"
        with patch("urllib.request.urlopen", side_effect=Exception("network down")):
            try:
                aichat.chat("sk-test", "m", [])
                assert False
            except aichat.AIChatError:
                pass

        winA = MainWindow()
        winA.show()
        assert winA.open_project(rootA) is True
        chat_idx = winA.side.tabs.indexOf(winA.side.chat_panel)
        assert winA.side.tabs.tabText(chat_idx) == tr("tab_chat")
        assert not winA.side.tabs.isTabEnabled(chat_idx)  # aucune clé → onglet grisé
        with patch.object(aichat, "load_credentials", return_value={"api_key": "sk-test", "model": "mistral-small-latest"}), \
             patch.object(aichat, "list_models", return_value=["mistral-small-latest"]), \
             patch.object(aichat, "chat", return_value="réponse IA"):
            winA._setup_chat()
            QTest.qWait(150)  # le thread de validation active l'onglet
            assert winA.side.tabs.isTabEnabled(chat_idx)
            import time as _time
            def _slow_chat(*a, **k):
                _time.sleep(0.4)
                return "réponse **en gras** avec ### titre"
            with patch.object(aichat, "chat", side_effect=_slow_chat):
                winA.side.chat_panel.input_edit.setText("question **brut** ?")
                winA.side.chat_panel._on_send()
                # pendant la requête : bulle « vous » encadrée + indicatif « L'IA réfléchit… » + saisie bloquée
                assert "#1a5fb4" in winA.side.chat_panel.history_view.toHtml()  # bulle « vous » bleue
                from cocoon.ui.chat_panel import _bubble
                bulle = _bubble("Vous", "<p>x</p>", "#1a5fb4", "#ffffff", "#174a8f", True)
                assert "border-radius:12px" in bulle and "border:1px solid" in bulle  # encadré coloré façon messagerie
                assert tr("chat_thinking") in winA.side.chat_panel.history_view.toPlainText()
                assert not winA.side.chat_panel.input_edit.isEnabled()
                QTest.qWait(700)
                html = winA.side.chat_panel.history_view.toHtml()
                plain = winA.side.chat_panel.history_view.toPlainText()
                assert "question" in plain and "en gras" in plain and "titre" in plain
                assert "font-weight" in html  # Markdown de l'IA interprété (gras rendu, plus de **)
                assert "**en gras**" not in html
                assert "**brut**" in html  # le message de l'utilisateur reste du texte brut (échappé)
                assert tr("chat_thinking") not in plain  # indicatif retiré à la réponse
                assert winA.side.chat_panel.input_edit.isEnabled()
            # « Nouvelle session » demande confirmation : non = conservé, oui = effacé
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
                winA.side.chat_panel._ask_new_session()
                assert "en gras" in winA.side.chat_panel.history_view.toPlainText()  # non confirmé → conservé
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                winA.side.chat_panel._ask_new_session()
                assert winA.side.chat_panel.history_view.toPlainText() == ""
            winA.side.chat_panel.new_session()
            assert winA.side.chat_panel.history_view.toPlainText() == ""
            winA.close_project()  # fermer le projet ferme la session (éphémère)
            assert not winA.side.tabs.isTabEnabled(chat_idx)
        tmpA.cleanup()

        # --- la clé enregistrée via le menu dédié « Chat IA… » active le chat SANS rouvrir le projet ---
        from cocoon.ui.ai_config_dialog import AIConfigDialog
        tmpB = tempfile.TemporaryDirectory()
        rootB = tmpB.name
        Project.create(rootB, "Chat2", "fr")
        winB = MainWindow()
        winB.show()
        assert winB.open_project(rootB) is True
        chat_idx_b = winB.side.tabs.indexOf(winB.side.chat_panel)
        assert not winB.side.tabs.isTabEnabled(chat_idx_b)  # pas de clé → grisé
        ai_menu = next(a.menu() for a in winB.menuBar().actions() if a.text() == tr("menu_ai"))
        assert any(a.text() == tr("menu_chat_config") for a in ai_menu.actions())  # menu IA dédié dans la barre de menu
        with patch.object(aichat, "load_credentials", return_value={"api_key": "sk-test", "model": "mistral-small-latest"}), \
             patch.object(aichat, "list_models", return_value=["mistral-small-latest"]), \
             patch.object(AIConfigDialog, "exec", lambda self: 1):  # dialogue Chat IA validé (clé enregistrée)
            winB.open_chat_config()  # doit revalider la clé et activer l'onglet
            QTest.qWait(150)
            assert winB.side.tabs.isTabEnabled(chat_idx_b)
        winB.close_project()
        tmpB.cleanup()
        # --- i18n : aucune chaîne ne doit contenir d'échappement littéral (\uXXXX) ni manquer ---
        from cocoon.core.i18n import STRINGS
        for lang, table in STRINGS.items():
            for key, value in table.items():
                assert "\\u" not in value, (lang, key, value)
        assert "{}" in tr("export_done") and tr("export_done").format("/tmp/x.pdf").endswith("/tmp/x.pdf")
        assert "définition" in tr("glossary_no_description_title")

        # --- Ctrl+Z / Ctrl+Maj+Z / Ctrl+Y : annuler / refaire dans l'éditeur ---
        tmpU = tempfile.TemporaryDirectory()
        winU = MainWindow()
        winU.show()
        pU = Project.create(tmpU.name, "Undo", "fr")
        nU = pU.add_node(title="Chapitre 1")
        assert winU.open_project(tmpU.name) is True
        winU._on_tree_clicked(winU._find_item(nU["id"]), 0)
        winU.editor.setPlainText("")
        QTest.keyClicks(winU.editor, "abc")
        assert winU.editor.toPlainText() == "abc"
        QTest.keyClick(winU.editor, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)  # Ctrl+Z
        assert winU.editor.toPlainText() == ""
        QTest.keyClick(winU.editor, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)  # Ctrl+Maj+Z
        assert winU.editor.toPlainText() == "abc"
        QTest.keyClick(winU.editor, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)  # retour arrière
        QTest.keyClick(winU.editor, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)  # Ctrl+Y = refaire aussi
        assert winU.editor.toPlainText() == "abc"
        winU.close_project()
        tmpU.cleanup()

        # --- vrac : l'arborescence démarre plus fine que la zone de texte ---
        tmpV = tempfile.TemporaryDirectory()
        winV = MainWindow()
        winV.show()
        Project.create(tmpV.name, "Vrac", "fr")
        assert winV.open_project(tmpV.name) is True
        sizes = winV.side.vrac_splitter.sizes()
        assert sizes[0] < sizes[1]  # arbre (gauche) plus étroit que l'éditeur (droite)
        winV.close_project()
        tmpV.cleanup()

        # --- tooltip fiche personnage au survol du nom dans l'éditeur ---
        tmpC = tempfile.TemporaryDirectory()
        rootC = tmpC.name
        pC = Project.create(rootC, "Perso", "fr")
        nC = pC.add_node(title="Chapitre 1")
        pC.add_character(firstname="Aeliana", lastname="", age="32", description="Chevalière errante du nord")
        winC = MainWindow()
        winC.show()
        assert winC.open_project(rootC) is True
        winC._on_tree_clicked(winC._find_item(nC["id"]), 0)
        winC.editor.setPlainText("Aeliana arrive au camp")
        cur = winC.editor.textCursor()
        cur.setPosition(3)  # sur « Aeliana »
        rect = winC.editor.cursorRect(cur)
        ev = _QME(_QEvT.Type.MouseMove, _QPF(rect.center()), _QPF(rect.center()),
                  Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
        winC.editor.eventFilter(winC.editor.viewport(), ev)
        QTest.qWait(500)
        tip = winC.editor._comment_tip
        assert tip is not None and tip.isVisible()
        assert "<b>Aeliana</b> :" in tip.text() and "Chevalière errante du nord" in tip.text() and "32" in tip.text()
        # les noms de personnages sont connus du glossaire fonctionnel : ils sont aussi surlignés en bleu
        from cocoon.ui.glossary_highlighter import GLOSSARY_COLOR
        winC.glossary_highlighter.rehighlight()
        blue = [fr for fr in winC.editor.document().firstBlock().layout().formats()
                if fr.format.foreground().color() == GLOSSARY_COLOR]
        assert any(fr.start <= 3 < fr.start + fr.length for fr in blue)  # « Aeliana » en bleu
        winC.close_project()
        tmpC.cleanup()

        # --- UX trio : aperçu avant export, F2 renommage inline, « Copier » sur bulle IA ---
        from PySide6.QtCore import QUrl as _QUrl
        from PySide6.QtGui import QGuiApplication as _QGuiApp
        from cocoon.ui.export_dialog import ExportDialog, PreviewDialog
        tmpW = tempfile.TemporaryDirectory()
        rootW = tmpW.name
        pW = Project.create(rootW, "UX", "fr")
        nW = pW.add_node(title="Chapitre 1")
        storage.write_document(rootW, nW["id"], "<p>Il était une fois</p>")
        winW = MainWindow()
        winW.show()
        assert winW.open_project(rootW) is True
        winW._on_tree_clicked(winW._find_item(nW["id"]), 0)
        # aperçu avant export : le bouton « Aperçu… » construit le manuscrit et l'affiche
        dlgW = ExportDialog(winW, preview_handler=lambda: winW._build_preview(dlgW))
        assert dlgW.preview_btn.isEnabled()
        with patch.object(PreviewDialog, "exec", return_value=1) as _prev_exec:
            dlgW._show_preview()
        assert _prev_exec.called
        # F2 = renommage inline du node sélectionné (comme le double-clic)
        winW.tree.setCurrentItem(winW._find_item(nW["id"]))
        winW._on_tree_double_clicked(winW.tree.currentItem(), 0)
        assert winW._inline_edit_id == nW["id"]
        item = winW._find_item(nW["id"])
        item.setText(0, "Prologue")
        winW._on_tree_item_changed(item, 0)
        assert winW.project.find(nW["id"])["title"] == "Prologue"
        assert Project.open(rootW).find(nW["id"])["title"] == "Prologue"  # persisté sur disque
        # « Copier » sur une bulle IA : lien copy:N dans le HTML, clic → presse-papiers
        from cocoon.core import aichat as _aichat
        with patch.object(_aichat, "load_credentials", return_value={"api_key": "sk", "model": "m"}), \
             patch.object(_aichat, "list_models", return_value=["m"]), \
             patch.object(_aichat, "chat", return_value="réponse à copier"):
            winW._setup_chat()
            QTest.qWait(150)
            winW.side.chat_panel.input_edit.setText("q")
            winW.side.chat_panel._on_send()
            QTest.qWait(150)
            html = winW.side.chat_panel.history_view.toHtml()
            assert "copy:1" in html and tr("chat_copy") in html
            _QGuiApp.clipboard().setText("")
            winW.side.chat_panel._on_anchor_clicked(_QUrl("copy:1"))
            assert _QGuiApp.clipboard().text() == "réponse à copier"
        winW.close_project()
        tmpW.cleanup()

        # --- page d'accueil : les menus exigeant un projet sont masqués (Projet, IA, Exporter, Son) ---
        tmpM = tempfile.TemporaryDirectory()
        winM = MainWindow()
        winM.show()
        hidden_on_home = ["menu_project", "menu_ai", "menu_export", "menu_sound"]
        visible_on_home = ["menu_file", "menu_view", "menu_help"]
        for name in hidden_on_home:
            assert not getattr(winM, name).menuAction().isVisible(), name
        for name in visible_on_home:
            assert getattr(winM, name).menuAction().isVisible(), name
        Project.create(tmpM.name, "Menus", "fr")
        assert winM.open_project(tmpM.name) is True
        for name in hidden_on_home:  # projet ouvert → menus réaffichés
            assert getattr(winM, name).menuAction().isVisible(), name
        winM.close_project()
        for name in hidden_on_home:  # retour à l'accueil → masqués à nouveau
            assert not getattr(winM, name).menuAction().isVisible(), name
        tmpM.cleanup()

        # --- export : tabulations préservées + réglages persistés + options délimiteur masquées (pas grisées) ---
        from cocoon.core import prefs
        from cocoon.core.manuscript import build_manuscript
        tmpE2 = tempfile.TemporaryDirectory()
        rootE2 = tmpE2.name
        pE2 = Project.create(rootE2, "Tabs", "fr")
        nE2 = pE2.add_node(title="Chapitre 1")
        storage.write_document(rootE2, nE2["id"], "<p>\t— Dialogue, dit-elle.</p><p>\t\tIndenté au fer.</p>")
        doc_tabs = build_manuscript(pE2, delimiter={"type": "none"})
        plain_tabs = doc_tabs.toPlainText()
        assert any(line.startswith("    ") for line in plain_tabs.splitlines())  # indentations conservées (espaces insécables)
        assert "\t" not in plain_tabs
        assert "&nbsp;" in doc_tabs.toHtml() or "\xa0" in doc_tabs.toHtml()
        # persistance : on change le format + délimiteur, on rouvre le dialogue → mêmes valeurs
        prefs.set_value("export_format", "pdf")
        prefs.set_value("export_delimiter", '{"type": "custom", "text": "***", "space_before": true, "space_after": false}')
        dlg1 = ExportDialog()
        assert dlg1.selected_format() == "pdf" and dlg1.delimiter()["type"] == "custom" and dlg1.custom_edit.text() == "***"
        assert not dlg1.space_after_check.isChecked()
        dlg1.format_box.setCurrentIndex(dlg1.format_box.findData("docx"))  # modification → persistée tout de suite
        assert prefs.get_value("export_format") == "docx"
        dlg2 = ExportDialog()  # réouverture → réglage restauré
        assert dlg2.selected_format() == "docx"
        # visibilité : « title » masque tout, « space » montre le compteur, « custom » montre texte + espaces
        dlg2.delimiter_box.setCurrentIndex(dlg2.delimiter_box.findData("title"))
        assert dlg2.space_spin.isHidden() and dlg2.custom_edit.isHidden()  # masqués (pas grisés)
        dlg2.delimiter_box.setCurrentIndex(dlg2.delimiter_box.findData("space"))
        assert not dlg2.space_spin.isHidden() and dlg2.custom_edit.isHidden()
        dlg2.delimiter_box.setCurrentIndex(dlg2.delimiter_box.findData("custom"))
        assert dlg2.space_spin.isHidden() and not dlg2.custom_edit.isHidden() and not dlg2.space_before_check.isHidden()
        tmpE2.cleanup()

    # synchro cloud (v3) : conteneur chiffré, push/pull, barre bas-gauche visible avec un projet ouvert
    from cocoon.core import cloud as cloud_mod
    with tempfile.TemporaryDirectory() as tmpC:
        win2 = MainWindow()
        assert win2.cloud_bar.isHidden()  # pas de projet ouvert -> barre cloud masquée
        proj2 = Project.create(os.path.join(tmpC, "cocon"), "CloudTest", "fr")
        nc = proj2.add_node(title="Chapitre 1")
        storage.write_document(os.path.join(tmpC, "cocon"), nc["id"], "<p>contenu cloud</p>")
        assert win2.open_project(os.path.join(tmpC, "cocon")) is True
        assert not win2.cloud_bar.isHidden()  # projet ouvert -> barre visible
        cloud_dir = os.path.join(tmpC, "cloud")
        cloud_mod.set_cloud_config(proj2.data, cloud_dir, "secret")
        res = cloud_mod.push_project(proj2.root, proj2.data)
        assert res["file"].endswith(cloud_mod.ENC_SUFFIX)
        st = cloud_mod.cloud_status(proj2.root, proj2.data)
        assert st["configured"] and st["remote"] and not st["local_modified"]
        storage.write_document(proj2.root, nc["id"], "<p>modif locale</p>")
        assert cloud_mod.cloud_status(proj2.root, proj2.data)["local_modified"]
        assert cloud_mod.pull_project(proj2.root, proj2.data)["status"] == "local_modified"
        assert cloud_mod.pull_project(proj2.root, proj2.data, force=True)["status"] == "ok"
        assert storage.read_document(proj2.root, nc["id"]) == "<p>contenu cloud</p>"
        win2.close_project(save=False)
        win2.close()

    # surlignage bleu des noms de personnages du glossaire (bouton Aa de la barre de formatage)
    from PySide6.QtGui import QTextDocument
    from cocoon.ui.glossary_highlighter import GlossaryHighlighter, GLOSSARY_COLOR
    with tempfile.TemporaryDirectory() as tmpG:
        pg = Project.create(os.path.join(tmpG, "cocon"), "G", "fr")
        pg.add_character(firstname="Alice")  # personnage sans âge ni description : nom seul, pas dans « Mots »
        pg.add_glossary_word("épée")
        doc = QTextDocument()
        doc.setPlainText("Alice manie l'épée")
        hl = GlossaryHighlighter(doc, lambda: pg.get_glossary_entries(), lambda: pg.character_names())
        hl.rehighlight()
        ranges = lambda: [(r.start, r.format.foreground().color() == GLOSSARY_COLOR)
                          for r in doc.firstBlock().layout().formats()]
        assert any(s == 0 and b for s, b in ranges())  # Alice en bleu (bouton actif par défaut)
        hl.set_character_highlight(False)
        assert not any(s == 0 and b for s, b in ranges())  # Alice plus en bleu
        assert any(b for s, b in ranges())  # « épée » reste en bleu
        win3 = MainWindow()
        assert win3.format_bar.btn_perso.isChecked()
        win3.format_bar.set_character_highlight_handler(hl.set_character_highlight)
        win3.format_bar.btn_perso.trigger()  # décoche -> plus de bleu sur les noms de persos
        assert not any(s == 0 and b for s, b in ranges())
        win3.close()

    # autocomplétion : Échap ferme le popup (raccourci fenêtre), popup visible même en bas de page, marge basse feuille
    from PySide6.QtGui import QTextCursor as _QC
    from cocoon.ui.main_window import EDITOR_SHEET_BOTTOM_PADDING
    with tempfile.TemporaryDirectory() as tmpA:
        pa = Project.create(os.path.join(tmpA, "cocon"), "AC", "fr")
        pa.add_glossary_word("Aeliana")
        wa = MainWindow()
        wa.show()
        assert wa.open_project(os.path.join(tmpA, "cocon")) is True
        def _type_end(text):
            wa.editor.setPlainText(text)
            c = wa.editor.textCursor()
            c.movePosition(_QC.MoveOperation.End)
            wa.editor.setTextCursor(c)
            wa.autocompleter.update()
        _type_end("Ael")
        assert wa.autocompleter.popup.isVisible()
        wa._exit_focus_if_active()  # Échap : ferme le popup d'abord
        assert not wa.autocompleter.popup.isVisible()
        _type_end(("ligne\n" * 200) + "Ael")  # curseur en bas de page
        pop = wa.autocompleter.popup
        vp = wa.editor.viewport()
        assert pop.isVisible() and pop.y() + pop.height() <= vp.height() + 1
        assert wa.editor.viewportMargins().bottom() == EDITOR_SHEET_BOTTOM_PADDING
        wa.close_project(save=False)
        wa.close()

    # majuscule automatique en début de phrase (début de paragraphe, après « . »/« ! »/« ? » + espace)
    with tempfile.TemporaryDirectory() as tmpM:
        pm = Project.create(os.path.join(tmpM, "cocon"), "Maj", "fr")
        nm = pm.add_node(title="Chapitre 1")
        wm = MainWindow()
        wm.show()
        assert wm.open_project(os.path.join(tmpM, "cocon")) is True
        wm._on_tree_clicked(wm._find_item(nm["id"]), 0)
        wm.editor.setPlainText("")
        QTest.keyClicks(wm.editor, "bonjour le monde. et voici! encore? oui")
        assert wm.editor.toPlainText() == "Bonjour le monde. Et voici! Encore? Oui"
        wm.editor.setPlainText("")
        QTest.keyClicks(wm.editor, "test abc")  # milieu de paragraphe : rien
        assert wm.editor.toPlainText() == "Test abc"
        wm.close_project(save=False)
        wm.close()

    # updater : parse_version / is_newer / find_asset_url / current_platform_asset_name
    from cocoon.core import updater
    assert updater.parse_version("v2.3.0") == (2, 3, 0)
    assert updater.parse_version("1.0") == (1, 0)
    assert updater.is_newer("v2.3.0", "2.2.0") is True
    assert updater.is_newer("v2.2.0", "2.2.0") is False
    assert updater.is_newer("v2.1.0", "2.2.0") is False
    rel = {"tag": "v2.3.0", "assets": [
        {"name": "Cocoon-windows-x64-setup.exe", "url": "https://example.com/setup.exe"},
        {"name": "Cocoon-linux-x86_64.AppImage", "url": "https://example.com/app.AppImage"},
    ]}
    plat = updater.current_platform_asset_name()
    url = updater.find_asset_url(rel)
    assert url is not None and url.startswith("https://"), (plat, url)
    assert updater.find_asset_url(rel, "Cocoon-windows-x64-setup.exe") == "https://example.com/setup.exe"
    assert updater.find_asset_url(rel, "inexistant.bin") is None

    # apply_pending_update en mode non gelé : no-op propre
    assert updater.apply_pending_update() is False

    print("smoke OK")


if __name__ == "__main__":
    run()

