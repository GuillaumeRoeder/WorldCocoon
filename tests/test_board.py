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
        assert len(item2.handles) == 4 and all(h.isVisible() for h in item2.handles.values())
        from types import SimpleNamespace
        from PySide6.QtCore import QPointF
        # poignée coin HAUT-GAUCHE (tl) : le coin opposé (br) reste fixe, échelle x3
        _corner3 = QPointF(2, 2)
        item2.mousePressEvent(SimpleNamespace(scenePos=lambda: item2.mapToScene(_corner3), button=lambda: Qt.MouseButton.LeftButton, modifiers=lambda: Qt.KeyboardModifier.NoModifier, accept=lambda: None))
        assert item2._resizing is True
        _triple = QPointF(item2.pixmap().width() * 3, item2.pixmap().height() * 3)
        item2.mouseMoveEvent(SimpleNamespace(scenePos=lambda: item2.mapToScene(_triple), accept=lambda: None))
        item2.mouseReleaseEvent(SimpleNamespace(accept=lambda: None))
        assert board_core.get_image(win.project.data, entries2[0]["id"])["scale"] == 3.0
        item2.setSelected(False)
        assert not any(h.isVisible() for h in item2.handles.values())

        # poignée coin BAS-DROIT (br) : c'est le br qui suit la souris, le coin OPPOSÉ (tl) reste fixe
        item2.setScale(1.0)
        _pos_before = item2.pos()
        _corner = QPointF(item2.pixmap().width() - 2, item2.pixmap().height() - 2)
        item2.mousePressEvent(SimpleNamespace(scenePos=lambda: item2.mapToScene(_corner), button=lambda: Qt.MouseButton.LeftButton, modifiers=lambda: Qt.KeyboardModifier.NoModifier, accept=lambda: None))
        assert item2._resizing is True
        _w, _h = item2.pixmap().width(), item2.pixmap().height()
        _opposite = QPointF(-_w, -_h)  # 2x la diagonale depuis le coin br, côté opposé
        item2.mouseMoveEvent(SimpleNamespace(scenePos=lambda: item2.mapToScene(_opposite), accept=lambda: None))
        assert board_core.get_image(win.project.data, entries2[0]["id"])["scale"] == 2.0
        assert item2.pos() == _pos_before  # le coin tl (opposé) est resté fixe
        item2.mouseReleaseEvent(SimpleNamespace(accept=lambda: None))
        assert item2._resizing is False
        # les cadres n'ont PAS de poignée de resize (ils s'adaptent au contenu) ; ils restent déplaçables
        from cocoon.ui.board_dialog import HandleItem
        assert HandleItem.ZONE >= 40 and HandleItem.SIZE >= 16  # très grande hit box + grosses poignées
        fe2 = dlg.add_frame(title="Coin")
        frame2 = next(f for f in dlg.scene.items() if isinstance(f, BoardFrame) and f.entry_id == fe2["id"])
        assert not hasattr(frame2, "handles") or not frame2.handles
        _fpos = frame2.pos()
        frame2.setPos(_fpos.x() + 40, _fpos.y() + 25)
        assert board_core.get_frame(win.project.data, fe2["id"])["x"] == _fpos.x() + 40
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
        e = board_core.get_frame(win.project.data, fe["id"])
        assert e["title_size"] == 32  # titre 2x plus gros par défaut
        assert dlg.frame_title_size.value() == 32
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
        # titre ancré en haut à gauche, AU-DESSUS du cadre (selon la hauteur du texte)
        assert frame.title_item.pos().x() == 4
        assert frame.title_item.pos().y() == -frame.title_item.boundingRect().height() - 4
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
        assert abs(gentry["x"] - (_rect.left() - 32)) < 0.01
        assert abs(gentry["w"] - (_rect.width() + 64)) < 0.01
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
        # pan aussi au bouton CENTRAL de la souris
        QTest.mousePress(dlg.view.viewport(), Qt.MouseButton.MiddleButton, pos=_QPoint(100, 100))
        QTest.mouseMove(dlg.view.viewport(), _QPoint(160, 140))
        QTest.mouseRelease(dlg.view.viewport(), Qt.MouseButton.MiddleButton, pos=_QPoint(160, 140))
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

        # --- sélection multiple par zone (rubber band) ---
        from PySide6.QtWidgets import QGraphicsView as _QGV
        assert dlg.view.dragMode() == _QGV.DragMode.RubberBandDrag

        # --- drop d'un fichier à la position de la souris (pas à l'origine) ---
        _drop_scene = QPointF(700, 500)
        dlg.view.filesDropped.emit([img_path], _drop_scene)
        e_drop = win.project.list_board_images()[-1]
        item_drop = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == e_drop["id"])
        _iw, _ih = item_drop.pixmap().width(), item_drop.pixmap().height()
        assert abs(item_drop.pos().x() - (_drop_scene.x() - _iw / 2)) < 0.01
        assert abs(item_drop.pos().y() - (_drop_scene.y() - _ih / 2)) < 0.01
        assert board_core.get_image(win.project.data, e_drop["id"])["x"] == item_drop.pos().x()

        # --- hit box des poignées en pixels écran : un clic à 100px du coin reste une poignée même dézoomé ---
        big = os.path.join(root, "big.png")
        _QPixmap(400, 300).save(big)
        e_big = dlg.add_image_files([big])[0]
        item_big = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == e_big["id"])
        assert item_big._corner_at(QPointF(100, 100)) is None  # zoom 1 : 100px > zone de 48px
        dlg.view.scale(0.25, 0.25)
        assert item_big._corner_at(QPointF(100, 100)) is not None  # dézoomé : la zone fait toujours 48px à l'écran
        dlg.view.scale(4.0, 4.0)

        # --- double-clic sur le canvas vide : bloc de texte à la position du clic ---
        from types import SimpleNamespace as _SN
        from PySide6.QtCore import QPointF as _QPointF
        n_texts = len(win.project.list_board_texts())
        _empty_scene = _QPointF(3000, 3000)
        _vp = dlg.view.mapFromScene(_empty_scene)
        assert dlg.view.itemAt(_vp) is None
        dlg.view.mouseDoubleClickEvent(_SN(button=lambda: Qt.MouseButton.LeftButton, position=lambda: _QPointF(_vp.x(), _vp.y()), accept=lambda: None))
        assert len(win.project.list_board_texts()) == n_texts + 1
        t2 = win.project.list_board_texts()[-1]
        assert abs(t2["x"] - _empty_scene.x()) < 0.01 and abs(t2["y"] - _empty_scene.y()) < 0.01
        dlg._delete_selected()

        # --- aperçu live : tant que le CENTRE de l'image est dans le cadre, il grandit en direct ---
        # --- s'éloigner (centre dehors) restaure la taille, lâcher applique, sortir retire et rétrécit ---
        e_p = dlg.add_image_files([img_path])[0]
        item_p = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == e_p["id"])
        fe_p = dlg.add_frame(title="Apercu")
        frame_p = next(f for f in dlg.scene.items() if isinstance(f, BoardFrame) and f.entry_id == fe_p["id"])
        # 1re image au centre du cadre -> assignée, le cadre s'ajuste au contenu
        item_p.setPos(frame_p.sceneBoundingRect().center() - _QPointF(20, 15))
        dlg._assign_item_to_frame(item_p)
        assert e_p["id"] in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        w1 = frame_p.rect().width()
        h1 = frame_p.rect().height()
        x1 = frame_p.pos().x()
        y1 = frame_p.pos().y()
        # 2e image dont le centre est dans le cadre mais qui dépasse du bord droit
        e_q = dlg.add_image_files([img_path])[0]
        item_q = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == e_q["id"])
        item_q.setPos(frame_p.pos().x() + frame_p.rect().width() - 20, frame_p.pos().y())
        assert dlg._frame_at(item_q) is frame_p
        dlg._on_item_hover(item_q)
        assert dlg._hover_frame is frame_p
        assert frame_p.rect().width() > w1  # le cadre a dynamiquement grandi
        assert board_core.get_frame(win.project.data, fe_p["id"])["w"] == w1  # rien de persisté pendant l'aperçu
        # l'image s'éloigne (centre dehors) : le cadre reprend sa taille, on peut la sortir
        item_q.setPos(5000, 5000)
        assert dlg._frame_at(item_q) is None
        dlg._on_item_hover(item_q)
        assert dlg._hover_frame is None
        assert frame_p.rect().width() == w1 and frame_p.rect().height() == h1
        assert frame_p.pos().x() == x1 and frame_p.pos().y() == y1
        # on revient puis on lâche : la taille aperçue est appliquée et persistée
        item_q.setPos(frame_p.pos().x() + frame_p.rect().width() - 20, frame_p.pos().y())
        dlg._on_item_hover(item_q)
        w_grown = frame_p.rect().width()
        dlg._assign_item_to_frame(item_q)
        assert e_q["id"] in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        assert frame_p.rect().width() == w_grown
        assert board_core.get_frame(win.project.data, fe_p["id"])["w"] == w_grown
        # l'image ressortie du cadre (centre loin) est retirée ET le cadre rétrécit au contenu restant
        item_q.setPos(5000, 5000)
        dlg._assign_item_to_frame(item_q)
        assert e_q["id"] not in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        assert frame_p.rect().width() == w1 and frame_p.rect().height() == h1
        # secouer une image qui est dans un cadre l'en éjecte
        item_p.setPos(frame_p.sceneBoundingRect().center() - _QPointF(20, 15))
        dlg._assign_item_to_frame(item_p)
        assert e_p["id"] in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        for _sx in (0, 30, 0, 30, 0):
            item_p._track_shake(_QPointF(frame_p.pos().x() + _sx, frame_p.pos().y() + 10))
        assert e_p["id"] not in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        dlg.delete_frame(fe_p["id"])
        dlg.close()

    print("test_board OK")


if __name__ == "__main__":
    run()
