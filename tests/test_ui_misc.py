import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import ensure_app, fresh_window
from unittest.mock import patch
from PySide6.QtCore import QPoint as _QPoint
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

        # --- illustration de DROITE dans le menu home (aussi en couche inférieure) ---
        _pix_r = win.home.decor_right_label.pixmap()
        assert _pix_r is not None and not _pix_r.isNull()
        _cr = _QPoint(win.home.width() - 24 - _pix_r.width() // 2, win.home.height() - 24 - _pix_r.height() // 2)
        assert win.home.childAt(_cr) is not win.home.decor_right_label
        # bords de l'image de droite transparents (dégradé alpha)
        _img_r = _pix_r.toImage()
        assert _img_r.pixelColor(0, _img_r.height() // 2).alpha() == 0
        assert _img_r.pixelColor(_img_r.width() // 2, _img_r.height() // 2).alpha() == 255

        # --- corbeille TOUJOURS en bas des arborescences (dernier item racine) ---
        from cocoon.ui.base_tree import TRASH_ID
        for tree in (win.tree, win.side.wiki_tree):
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

    print("test_ui_misc OK")


if __name__ == "__main__":
    run()
