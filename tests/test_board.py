import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import os
from helpers import ensure_app, fresh_window
from PySide6.QtCore import QPoint as _QPoint
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from cocoon.ui.main_window import MainWindow


def run() -> None:
    """Tests thématiques offscreen."""
    ensure_app()
    tmp, win, project, n1, n2 = fresh_window()
    with tmp:
        root = tmp.name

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

        # clic dans le COIN (poignée cachée) = resize, pas déplacement de l'image
        from types import SimpleNamespace
        from PySide6.QtCore import QPointF
        _corner = QPointF(item2.pixmap().width() - 2, item2.pixmap().height() - 2)
        _pos_before = item2.pos()
        _ev_press = SimpleNamespace(scenePos=lambda: item2.mapToScene(_corner), button=lambda: Qt.MouseButton.LeftButton, accept=lambda: None)
        item2.mousePressEvent(_ev_press)
        assert item2._resizing is True
        _big = QPointF(item2.pixmap().width() * 2, item2.pixmap().height() * 2)
        _ev_move = SimpleNamespace(scenePos=lambda: item2.mapToScene(_big), accept=lambda: None)
        item2.mouseMoveEvent(_ev_move)
        assert board_core.get_image(win.project.data, entries2[0]["id"])["scale"] == 2.0
        assert item2.pos() == _pos_before
        _ev_rel = SimpleNamespace(accept=lambda: None)
        item2.mouseReleaseEvent(_ev_rel)
        assert item2._resizing is False
        # idem pour un cadre
        fe2 = dlg.add_frame(title="Coin")
        frame2 = next(f for f in dlg.scene.items() if isinstance(f, BoardFrame) and f.entry_id == fe2["id"])
        _fc = QPointF(frame2.rect().width() - 2, frame2.rect().height() - 2)
        _fpos = frame2.pos()
        frame2.mousePressEvent(SimpleNamespace(scenePos=lambda: frame2.mapToScene(_fc), button=lambda: Qt.MouseButton.LeftButton, accept=lambda: None))
        assert frame2._resizing is True
        frame2.mouseMoveEvent(SimpleNamespace(scenePos=lambda: frame2.mapToScene(QPointF(600, 500)), accept=lambda: None))
        _e2 = board_core.get_frame(win.project.data, fe2["id"])
        assert _e2["w"] == 600 and _e2["h"] == 500 and frame2.pos() == _fpos
        frame2.mouseReleaseEvent(SimpleNamespace(accept=lambda: None))
        dlg.delete_frame(fe2["id"])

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
        # taille de police du titre (spinbox de la section cadre)
        dlg.frame_title_size.setValue(28)
        assert board_core.get_frame(win.project.data, fe["id"])["title_size"] == 28
        assert frame.title_item.font().pointSize() == 28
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

    print("test_board OK")


if __name__ == "__main__":
    run()
