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

    print("test_ui_misc OK")


if __name__ == "__main__":
    run()
