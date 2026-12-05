import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import ensure_app, fresh_window
from unittest.mock import patch
from PySide6.QtCore import QPoint as _QPoint
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import QMessageBox
from cocoon.core.i18n import tr
from cocoon.ui.main_window import MainWindow


def run() -> None:
    """Tests thématiques offscreen."""
    ensure_app()
    tmp, win, project, n1, n2 = fresh_window()
    with tmp:
        from cocoon.ui.sticker_dialog import StickerDialog

        # --- gestionnaire de stickers dans le menu Projet ---
        _proj_menu = next(a.menu() for a in win.menuBar().actions() if a.text() == tr("menu_project"))
        assert any(a.text() == tr("manage_stickers") for a in _proj_menu.actions())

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

        # --- corbeille TOUJOURS en bas des arborescences (dernier item racine) ---
        from cocoon.ui.base_tree import TRASH_ID
        for tree in (win.tree, win.side.vrac_tree):
            root = tree.invisibleRootItem()
            last = root.child(root.childCount() - 1)
            assert last.data(0, 1) == TRASH_ID or "Corbeille" in last.text(0) or "\U0001f5d1" in last.text(0)

        # --- icône de tête à côté du titre du panneau personnages ---
        assert win.characters_panel.title_icon.pixmap() is not None
        assert not win.characters_panel.title_icon.pixmap().isNull()

        # --- la barre Ctrl+F ne dépasse jamais de la zone éditeur (fenêtre étroite) ---
        win.open_find_bar()
        assert win.find_bar.isVisible()
        win.editor_container.resize(320, 300)
        QApplication.processEvents()
        assert 0 <= win.find_bar.x()
        assert win.find_bar.x() + win.find_bar.width() <= win.editor_container.width()
        win.find_bar.close_bar()

        # --- feuille de l'éditeur : texte noir + marge 28 px (viewport margins, pas de padding QSS
        # qui insettrait la scrollbar) même en thème sombre ---
        _ss = win.editor.styleSheet()
        assert "color: #1a1a1a" in _ss and "padding" not in _ss
        _m = win.editor.viewportMargins()
        assert _m.left() == 28 and _m.right() == 28 and _m.top() == 28

        # --- zoom UI Ctrl++ / Ctrl+- : facteur persisté et appliqué ---
        from cocoon.core import prefs
        _s0 = prefs.ui_scale()
        win._scale_ui(1.25)
        assert prefs.ui_scale() > _s0
        win._scale_ui(0.8)
        assert abs(prefs.ui_scale() - _s0) < 1e-6
        win._zoom_in_shortcut  # raccourcis enregistrés
        assert win._zoom_in_shortcut.key().toString() in ("Ctrl++", "Ctrl+=", "Meta++")
        assert len(win._zoom_shortcuts) == 4  # Ctrl++ / Ctrl+= / Ctrl+- / Ctrl+0 explicites
        win._reset_ui_scale()
        assert abs(prefs.ui_scale() - 1.0) < 1e-6
        # l'éditeur laisse passer Ctrl++/Ctrl+-/Ctrl+0 (zoom UI) sans insérer de texte
        from PySide6.QtGui import QKeyEvent as _QKE
        _before = win.editor.toPlainText()
        for _k in (Qt.Key.Key_Plus, Qt.Key.Key_Equal, Qt.Key.Key_Minus, Qt.Key.Key_0):
            win.editor.keyPressEvent(_QKE(_QKE.Type.KeyPress, _k, Qt.KeyboardModifier.ControlModifier, ""))
        assert win.editor.toPlainText() == _before
        # texte de l'éditeur plus grand (13 pt) sans changer la famille de police
        assert win.editor.document().defaultFont().pointSize() == 13
        # police des menus réduite (10 pt) dans le QSS du thème courant
        from cocoon.ui.themes import current_theme
        _qss = (Path(__file__).resolve().parent.parent / "cocoon" / "resources" / "styles" / f"{current_theme()}.qss").read_text(encoding="utf-8")
        assert "QMenu {\n    font-size: 10pt;" in _qss and "QMenuBar { font-size: 10pt;" in _qss
        # tailles réduites : noms de personnages 10 pt, label Backups de l'accueil 9 pt
        assert "QLabel#character_name { font-size: 10pt; }" in _qss
        assert "HomePage QLabel#backups_label { font-size: 9pt; }" in _qss
        # popups plus compactes (texte + boutons à 10pt) et petits boutons ▸/✕ des personnages (9pt)
        assert "QDialog { font-size: 10pt; }" in _qss
        assert "QDialog QPushButton, QDialog QToolButton { font-size: 10pt;" in _qss
        assert "QListWidget#character_list QToolButton { font-size: 9pt;" in _qss
        # contenus des dialogues (options projet, pastilles, stats) et sélecteur de fichier à 10 pt aussi
        assert "QDialog QLabel, QDialog QComboBox" in _qss and "QDialog QTableWidget, QDialog QTabWidget { font-size: 10pt; }" in _qss
        assert "QFileDialog { font-size: 10pt; }" in _qss
        assert "QFileDialog QLabel" in _qss and "QFileDialog QTreeView" in _qss

        # --- onglets Notes PAR NODE (haut du panneau droit) ---
        # bloc Notes lié au node ouvert : masqué sans node, visible avec un node
        win.tree.clearSelection()
        win._on_tree_selection_changed()
        assert win.side.notes_container.isHidden()
        assert win.side.current_doc_id is None
        win._on_tree_clicked(win.tree.topLevelItem(0).child(0), 0)  # ouvre n1
        doc1 = win.current_doc_id
        assert not win.side.notes_container.isHidden()
        # note par défaut « Note » créée à l'ouverture du node
        assert [t["name"] for t in win.project.list_node_notes(doc1)] == ["Note"]
        # ajout d'une note sur CE node : elide + tooltip + « + » en dernier
        e_tab = win.project.add_node_note(doc1, "Un nom de note tres long pour tester la troncature")
        win.side.reload_note_tabs()
        bar = win.side.notes_tabs.tabBar()
        idx = win.side._tab_index_for(e_tab["id"])
        assert idx is not None and idx < bar.count() - 1
        assert bar.tabText(idx) and bar.tabToolTip(idx) == e_tab["name"]
        assert bar.elideMode() == Qt.TextElideMode.ElideRight
        assert bar.tabText(bar.count() - 1) == "+"
        _ne = win.side._note_editors[e_tab["id"]]
        assert _ne.document().defaultFont().pointSize() == 13  # taille fixe 13 pt
        assert _ne.fontPointSize() == 13
        assert not hasattr(win.side, "note_size_box")  # plus de réglage de taille dans les notes
        _ne.setPlainText("contenu test")
        QApplication.processEvents()
        assert next(t for t in win.project.list_node_notes(doc1) if t["id"] == e_tab["id"])["content"]
        # collage dans une note : texte remis à la police/taille dédiées aux notes (13 pt)
        from PySide6.QtCore import QMimeData as _QMime
        md = _QMime()
        md.setText("texte collé")
        _ne.insertFromMimeData(md)
        assert "texte collé" in _ne.toPlainText()
        assert _ne.textCursor().charFormat().font().pointSize() == 13
        # renommage / suppression (persistés sur le node)
        assert win.project.rename_node_note(doc1, e_tab["id"], "Ma note renommee")
        assert next(t for t in win.project.list_node_notes(doc1) if t["id"] == e_tab["id"])["name"] == "Ma note renommee"
        assert win.side._tab_index_for(e_tab["id"]) is not None
        assert win.project.remove_node_note(doc1, e_tab["id"]) is True
        win.side.reload_note_tabs()
        assert win.side._tab_index_for(e_tab["id"]) is None
        # il reste une seule note -> suppression interdite (grisé), le « + » reste dispo
        assert len(win.project.list_node_notes(doc1)) == 1
        bar2 = win.side.notes_tabs.tabBar()
        assert bar2.tabText(bar2.count() - 1) == "+"
        assert win.side._first_note_index() is not None
        # les notes sont bien PAR NODE : l'autre node a sa propre note par défaut, indépendante
        win._on_tree_clicked(win.tree.topLevelItem(0).child(1), 0)  # ouvre n2
        doc2 = win.current_doc_id
        assert doc2 != doc1
        assert [t["name"] for t in win.project.list_node_notes(doc2)] == ["Note"]
        assert len(win.project.list_node_notes(doc1)) == 1  # inchangé
        win._on_tree_clicked(win._find_item(doc1), 0)  # retour sur n1
        assert len(win.project.list_node_notes(doc1)) == 1
        assert win.side._tab_index_for(win.project.list_node_notes(doc1)[0]["id"]) is not None

        # --- commentaires sur sélection dans l'éditeur ---
        from PySide6.QtGui import QTextCursor as _QTC
        from PySide6.QtTest import QTest as _QTest
        from cocoon.core.project import Project as _Project, shift_comment_offsets as _shift
        top = win.tree.topLevelItem(0).child(0)
        win._on_tree_clicked(top, 0)
        assert win.current_doc_id == n1["id"]
        win.editor.setPlainText("Bonjour le monde")
        cur = win.editor.textCursor()
        cur.setPosition(10)
        cur.setPosition(15, _QTC.MoveMode.KeepAnchor)
        win.editor.setTextCursor(cur)
        c = win._add_comment_at_selection("la fin", "yellow")
        assert c is not None and c["start"] == 10 and c["end"] == 15
        assert win.project.list_comments(n1["id"])[0]["text"] == "la fin"
        assert _Project.open(tmp.name).list_comments(n1["id"])[0]["color"] == "yellow"
        assert win.editor.comment_at(12)["id"] == c["id"] and win.editor.comment_at(3) is None
        assert len(win.editor.extraSelections()) == 1
        cur = win.editor.textCursor()
        cur.setPosition(0)
        win.editor.setTextCursor(cur)
        _QTest.keyClicks(win.editor, "XX")
        comments = win.project.list_comments(n1["id"])
        assert comments[0]["start"] == 12 and comments[0]["end"] == 17, comments
        cur = win.editor.textCursor()
        cur.setPosition(12)
        cur.setPosition(14, _QTC.MoveMode.KeepAnchor)
        win.editor.setTextCursor(cur)
        menu_sel = win._build_editor_context_menu(_QPoint(5, 5))
        assert any(a.text() == tr("editor_add_comment") for a in menu_sel.actions())
        cur = win.editor.textCursor()
        cur.setPosition(13)
        win.editor.setTextCursor(cur)
        menu_c = win._build_editor_context_menu(_QPoint(5, 5))
        assert any(a.text() == tr("editor_remove_comment") for a in menu_c.actions())
        # ajout via la popup : grande zone de texte + couleur choisie dans la liste prédéfinie
        from cocoon.ui.comment_dialog import CommentDialog
        cur = win.editor.textCursor()
        cur.setPosition(0)
        cur.setPosition(7, _QTC.MoveMode.KeepAnchor)
        win.editor.setTextCursor(cur)

        def fill_comment(d):
            d.text_edit.setPlainText("note popup")
            d.color_combo.setCurrentIndex(d.color_combo.findData("red"))
            return 1

        with patch.object(CommentDialog, "exec", fill_comment):
            win._ask_add_comment()
        c2 = win.project.list_comments(n1["id"])[-1]
        assert c2["text"] == "note popup" and c2["color"] == "red" and c2["start"] == 0 and c2["end"] == 7
        assert len(win.editor.extraSelections()) == 2
        # surlignage bien visible : bande de couleur (alpha 150)
        assert win.editor.extraSelections()[0].format.background().color().alpha() == 150
        # au survol d'une zone commentée : grand tooltip personnalisé, fond = couleur du commentaire (rouge #ef9a9a ici)
        from PySide6.QtCore import QEvent as _QEv, QPointF as _QPF
        from PySide6.QtGui import QMouseEvent as _QME
        ev = _QME(_QEv.Type.MouseMove, _QPF(5, 5), _QPF(50, 50), Qt.MouseButton.NoButton, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
        win.editor.eventFilter(win.editor.viewport(), ev)
        tip = win.editor._comment_tip
        assert tip is not None and tip.isVisible() and tip.text() == "note popup"
        assert "#ef9a9a" in tip.styleSheet() and "12pt" in tip.styleSheet()
        # la barre de recherche ne doit pas écraser le surlignage des commentaires (et inversement)
        win.open_find_bar()
        win.find_bar.research()
        assert len(win.editor.extraSelections()) >= 2
        win.find_bar.close_bar()
        assert len(win.editor.extraSelections()) == 2
        assert win._remove_comment_at(13) is True
        assert win._remove_comment_at(3) is True
        assert win.project.list_comments(n1["id"]) == []
        assert win._remove_comment_at(3) is False
        assert _shift([{"start": 5, "end": 10}], 2, 0, 3) == [{"start": 8, "end": 13}]
        assert _shift([{"start": 5, "end": 10}], 7, 2, 0) == [{"start": 5, "end": 8}]
        assert _shift([{"start": 5, "end": 6}], 5, 1, 0) == []
        # action « nettoyer » du menu contextuel : titre FR explicite
        assert tr("editor_clean") == "Nettoyer le texte (tabulations, lignes vides)\u2026"
        # suggestions orthographiques avec timeout borné (anti-freeze au clic droit sur un mot fautif)
        from cocoon.core.spell import suggest_with_timeout

        class _SlowChecker:
            active = True

            def suggest(self, w):
                import time
                time.sleep(5)
                return ["x"]

        class _FastChecker:
            active = True

            def suggest(self, w):
                return ["sugg1", "sugg2"]

        assert suggest_with_timeout(_SlowChecker(), "s'éffraient", timeout=0.2) == []
        assert suggest_with_timeout(_FastChecker(), "maison") == ["sugg1", "sugg2"]
        assert suggest_with_timeout(None, "x") == []

    print("test_ui_misc OK")


if __name__ == "__main__":
    run()
