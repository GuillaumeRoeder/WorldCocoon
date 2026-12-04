import os
import sys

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

        # --- onglets Notes (haut du panneau droit) : ajout via projet, elide+tooltip, suppression ---
        e_tab = win.project.add_note_tab("Un nom de note très long pour tester la troncature")
        win.side.reload_note_tabs()
        bar = win.side.notes_tabs.tabBar()
        idx = win.side._tab_index_for(e_tab["id"])
        assert idx is not None and idx < bar.count() - 1  # avant le « + »
        assert bar.tabText(idx) and bar.tabToolTip(idx) == e_tab["name"]
        assert bar.elideMode() == Qt.TextElideMode.ElideRight
        assert bar.tabText(bar.count() - 1) == "+"  # onglet « + » en dernier
        win.side._note_editors[e_tab["id"]].setPlainText("contenu test")
        QApplication.processEvents()
        assert next(t for t in win.project.list_note_tabs() if t["id"] == e_tab["id"])["content"]
        # note par défaut « Note » créée à l'ouverture du projet
        assert any(t["name"] == "Note" for t in win.project.list_note_tabs())
        # renommage
        assert win.project.rename_note_tab(e_tab["id"], "Ma note renommée")
        assert next(t for t in win.project.list_note_tabs() if t["id"] == e_tab["id"])["name"] == "Ma note renommée"
        assert win.side._tab_index_for(e_tab["id"]) is not None
        assert win.project.remove_note_tab(e_tab["id"]) is True
        win.side.reload_note_tabs()
        assert win.side._tab_index_for(e_tab["id"]) is None
        # il reste une seule note -> suppression interdite (grisée), le « + » reste dispo
        assert len(win.project.list_note_tabs()) == 1
        bar2 = win.side.notes_tabs.tabBar()
        assert bar2.tabText(bar2.count() - 1) == "+"
        assert win.side._first_note_index() is not None

    print("test_ui_misc OK")


if __name__ == "__main__":
    run()
