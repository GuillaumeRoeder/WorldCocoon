import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import os
from helpers import ensure_app, fresh_window
from PySide6.QtCore import QPoint as _QPoint
from PySide6.QtCore import QPointF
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
        assert not winN2.btn_board.icon().isNull() and not winN2.btn_board.isEnabled()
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

        # --- resize d'une image par les BOUTONS Taille +/- de la barre (plus de poignées) ---
        from cocoon.ui.board_dialog import BoardItem, BoardFrame
        entries2 = dlg.add_image_files([img_path])
        item2 = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == entries2[0]["id"])
        item2.setSelected(True)
        dlg.btn_scale_up.click()
        dlg.btn_scale_up.click()
        assert abs(board_core.get_image(win.project.data, entries2[0]["id"])["scale"] - 1.25 ** 2) < 0.01
        dlg.btn_scale_down.click()
        assert abs(board_core.get_image(win.project.data, entries2[0]["id"])["scale"] - 1.25) < 0.01
        item2.setSelected(False)
        dlg.btn_scale_up.click()  # rien de sélectionné : no-op
        assert abs(board_core.get_image(win.project.data, entries2[0]["id"])["scale"] - 1.25) < 0.01
        # les cadres n'ont pas de poignée de resize (ils s'adaptent au contenu) ; ils restent déplaçables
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
        # pan démarré SUR une image (bouton central) : l'item a le grab souris, le pan doit quand même marcher
        from cocoon.ui.board_dialog import _forward_pan_to_view, _pan_move_if_active, _pan_stop_if_active
        from types import SimpleNamespace as _SN3
        h0 = dlg.view.horizontalScrollBar().value()
        v0 = dlg.view.verticalScrollBar().value()
        _it = next(i for i in dlg.scene.items() if isinstance(i, BoardItem))
        assert _forward_pan_to_view(_it, _SN3(button=lambda: Qt.MouseButton.MiddleButton, scenePos=lambda: QPointF(0, 0), accept=lambda: None))
        assert dlg.view._panning is True
        _pan_move_if_active(_it, _SN3(scenePos=lambda: QPointF(60, 40), accept=lambda: None))
        assert (dlg.view.horizontalScrollBar().value(), dlg.view.verticalScrollBar().value()) != (h0, v0)
        _pan_stop_if_active(_it, _SN3(accept=lambda: None))
        assert dlg.view._panning is False
        # bouton recentrer en bas à droite du canvas
        dlg.view.scale(2.0, 2.0)
        dlg.btn_recenter.click()
        assert abs(dlg.view.transform().m11() - 1.0) < 0.01

        # --- v1.7 : blocs de texte + icônes des boutons d'ajout ---
        from cocoon.ui.board_dialog import BoardTextItem
        assert not dlg.btn_add.icon().isNull() and not dlg.btn_frame.icon().isNull() and not dlg.btn_text.icon().isNull()
        te = dlg.add_text("Titre")
        titem = next(i for i in dlg.scene.items() if isinstance(i, BoardTextItem))
        assert titem.entry_id == te["id"] and titem.toPlainText() == "Titre"
        # texte NOIR par défaut, déplaçable (pas d'édition au simple clic), double-clic = mode édition
        assert titem.defaultTextColor().name() == "#1a1a1a"
        assert titem.textInteractionFlags() == Qt.TextInteractionFlag.NoTextInteraction
        from types import SimpleNamespace as _SN2
        titem.mouseDoubleClickEvent(_SN2(accept=lambda: None))
        assert titem.textInteractionFlags() == Qt.TextInteractionFlag.TextEditorInteraction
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

        # --- ordre z des images (clic droit : avant/arrière/premier plan/arrière-plan), persisté ---
        e_z1 = dlg.add_image_files([img_path])[0]
        e_z2 = dlg.add_image_files([img_path])[0]
        item_z1 = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == e_z1["id"])
        item_z2 = next(i for i in dlg.scene.items() if isinstance(i, BoardItem) and i.entry_id == e_z2["id"])
        assert item_z2.zValue() > item_z1.zValue()
        dlg._set_z_order(item_z2, "back")
        assert item_z2.zValue() < item_z1.zValue()
        assert board_core.get_image(win.project.data, e_z2["id"])["z"] < board_core.get_image(win.project.data, e_z1["id"])["z"]
        dlg._set_z_order(item_z2, "front")
        assert item_z2.zValue() > item_z1.zValue()
        dlg._set_z_order(item_z2, "backward")
        assert item_z2.zValue() < item_z1.zValue()
        dlg._set_z_order(item_z1, "forward")
        assert item_z1.zValue() > item_z2.zValue()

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
        # sensibilité /5 : ±10px ne déclenchent plus (amplitude < 20px)
        for _sx in (0, 10, 0, 10, 0, 10, 0):
            item_p._track_shake(_QPointF(frame_p.pos().x() + _sx, frame_p.pos().y() + 10))
        assert e_p["id"] in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        # 4 inversions à ±25px en moins de 0,6s déclenchent
        for _sx in (0, 25, 0, 25, 0, 25, 0):
            item_p._track_shake(_QPointF(frame_p.pos().x() + _sx, frame_p.pos().y() + 10))
        assert e_p["id"] not in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        # éjection collante : tant qu'on reste cliqué, l'image secouée ne rentre plus dans un cadre
        assert item_p._ejected is True
        item_p.setPos(frame_p.sceneBoundingRect().center() - _QPointF(20, 15))
        dlg._on_item_hover(item_p)
        assert dlg._hover_frame is None
        dlg._assign_item_to_frame(item_p)
        assert e_p["id"] not in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        item_p._ejected = False  # nouveau drag : on peut réassigner
        dlg._on_item_press(item_p)  # nouveau clic : bannissement levé
        # bouger une image DANS son cadre : tant qu'elle chevauche le cadre, il s'adapte à son contenu
        item_p.setPos(frame_p.sceneBoundingRect().center() - _QPointF(20, 15))
        dlg._assign_item_to_frame(item_p)
        item_q.setPos(frame_p.sceneBoundingRect().center() - _QPointF(20, 15))
        dlg._assign_item_to_frame(item_q)
        assert e_p["id"] in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        assert e_q["id"] in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        w_in = frame_p.rect().width()
        item_p.setPos(frame_p.pos().x() + frame_p.rect().width() - 5, frame_p.pos().y())  # centre dehors, chevauchement
        assert dlg._frame_at(item_p) is frame_p
        dlg._on_item_hover(item_p)
        assert frame_p.rect().width() > w_in  # le cadre a suivi l'image en direct
        dlg._assign_item_to_frame(item_p)
        assert board_core.get_frame(win.project.data, fe_p["id"])["w"] == frame_p.rect().width()
        # Dégrouper : seule l'image cliquée sort du cadre (les autres restent groupées),
        # et le cadre est banni jusqu'au prochain clic
        assert e_p["id"] in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        assert e_q["id"] in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        dlg._ungroup_item(item_p)
        assert e_p["id"] not in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        assert e_q["id"] in board_core.get_frame(win.project.data, fe_p["id"])["images"]
        item_p.setPos(frame_p.sceneBoundingRect().center() - _QPointF(20, 15))
        assert dlg._frame_at(item_p) is None  # cadre banni : pas de réassignation
        dlg._on_item_press(item_p)  # nouveau clic : bannissement levé
        assert dlg._frame_at(item_p) is frame_p
        # Ctrl+S dans le canvas sauvegarde le projet
        from unittest.mock import patch as _patch
        with _patch.object(dlg.project, "save") as _m:
            dlg._save()
            _m.assert_called_once()
        dlg.delete_frame(fe_p["id"])
        dlg.close()

    print("test_board OK")


if __name__ == "__main__":
    run()
