import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import ensure_app, fresh_window
from unittest.mock import patch
from PySide6.QtCore import QPoint as _QPoint
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMessageBox
from cocoon.core.i18n import tr
from cocoon.core.project import Project
from cocoon.ui.main_window import MainWindow


def run() -> None:
    """Tests thématiques offscreen."""
    ensure_app()
    tmp, win, project, n1, n2 = fresh_window()
    with tmp:
        root = tmp.name
        winCh = win
        panel = win.characters_panel
        p_ch = Project.open(root)
        from cocoon.ui.character_dialog import CharacterDialog
        from PySide6.QtWidgets import QAbstractItemView as _QAIV

        winCh = MainWindow()
        winCh.show()
        assert winCh.open_project(root) is True
        panel = winCh.characters_panel
        assert panel.list.count() == 1
        p_ch = Project.open(root)
        assert p_ch.list_characters() == []
        c1 = p_ch.add_character("Aeliana", "V.", "127", "Elfe")
        assert p_ch.get_character(c1["id"])["name"] == "Aeliana V."
        assert p_ch.get_character(c1["id"])["firstname"] == "Aeliana" and p_ch.get_character(c1["id"])["lastname"] == "V."
        assert Project.open(root).list_characters()[0]["age"] == "127"
        assert p_ch.update_character(c1["id"], "Aeliana", "V.", "128", "Elfe ancienne")
        assert Project.open(root).get_character(c1["id"])["name"] == "Aeliana V."
        assert p_ch.update_character("inconnu", "x", "", "", "") is False
        panel.set_project(p_ch)
        assert panel.list.count() == 1
        # noms de personnages connus en fond (autocomplétion + correcteur) mais PAS dans la liste Mots
        assert p_ch.character_names() == ["Aeliana", "Aeliana V.", "V."]  # prénom et nom = entités séparées
        assert "Aeliana V." not in p_ch.get_glossary()
        assert "Aeliana V." in winCh._autocomplete_words()
        winCh._refresh_spell_checker()
        assert winCh._spell_checker is not None and "aeliana" in winCh._spell_checker.user_words
        # suppression du personnage -> nom retiré du fond
        assert p_ch.remove_character(c1["id"]) is True
        assert p_ch.character_names() == []
        assert "Aeliana V." not in winCh._autocomplete_words()
        # réorganisation par glisser-déposer : ordre persisté
        assert panel.list.dragDropMode() == _QAIV.DragDropMode.InternalMove
        p_ch.add_character("Bruno", "", "40", "Mage")
        p_ch.add_character("Zoe", "", "22", "Voleuse")
        ids = [c["id"] for c in p_ch.list_characters()]
        p_ch.reorder_characters([ids[2], ids[0], ids[1]])
        assert [c["name"] for c in Project.open(root).list_characters()] == ["Zoe", "Aeliana V.", "Bruno"]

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
            dlg.firstname_edit.setText("Kael")
            dlg.lastname_edit.setText("le Bravache")
            return 1

        with patch.object(CharacterDialog, "exec", edit_kael):
            assert panel._open_sheet(cid) is True
        assert Project.open(root).get_character(cid)["name"] == "Kael le Bravache"  # affiché « Prénom Nom"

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
        assert p_ch.update_character(c1["id"], "Aeliana", "V.", "127", "desc", s1["id"]) is True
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

        # --- propagation : changer la couleur d'une pastille met à jour le point des personnages ---
        from PySide6.QtWidgets import QLabel as _QLabel
        s2 = p_ch.add_sticker("#3aa0ff", "Secondaire")
        p_ch.set_character_sticker(c1["id"], s2["id"])
        panel.refresh()

        def dot_color():
            row = panel.list.itemWidget(panel.list.item(0))
            dots = [w for w in row.findChildren(_QLabel) if not w.pixmap().isNull()]
            return dots[0].pixmap().toImage().pixelColor(7, 7).name() if dots else None

        assert dot_color() == "#3aa0ff"
        p_ch.update_sticker(s2["id"], "#ff00ff", "Secondaire")
        panel.refresh()
        assert dot_color() == "#ff00ff"

        # le gestionnaire de pastilles (menu Projet) rafraîchit aussi le panneau personnages via changed
        from cocoon.ui.sticker_dialog import StickerDialog
        captured = {}

        def fake_exec(dlg):
            captured["dlg"] = dlg
            return 0

        with patch.object(StickerDialog, "exec", fake_exec):
            winCh._manage_stickers()
        p_ch.update_sticker(s2["id"], "#00ff00", "Secondaire")
        captured["dlg"].changed.emit()
        assert dot_color() == "#00ff00"

        # --- champs libres de la fiche (titre + taille petit/moyen/grand + texte, persistés, supprimables) ---
        assert p_ch.list_character_fields(c1["id"]) == []
        f1 = p_ch.add_character_field(c1["id"], "Surnom", "small", "Ael")
        f2 = p_ch.add_character_field(c1["id"], "Histoire", "large", "Née en…")
        assert f1 is not None and f2 is not None
        stored = Project.open(root).get_character(c1["id"])["fields"]
        assert [f["title"] for f in stored] == ["Surnom", "Histoire"]
        assert stored[0]["size"] == "small" and stored[1]["size"] == "large"
        assert p_ch.add_character_field("inconnu", "x") is None
        # taille invalide ramenée à medium ; update_character ne touche pas aux champs libres
        assert p_ch.set_character_fields(c1["id"], [{"id": f1["id"], "title": "Surnom", "size": "huge", "text": "Ael"}]) is True
        assert Project.open(root).get_character(c1["id"])["fields"][0]["size"] == "small"  # taille invalide -> petit
        p_ch.update_character(c1["id"], "Aeliana", "V.", "127", "desc")
        assert len(Project.open(root).get_character(c1["id"])["fields"]) == 1
        assert p_ch.remove_character_field(c1["id"], f2["id"]) is True
        assert p_ch.remove_character_field(c1["id"], f2["id"]) is False
        assert p_ch.list_character_fields(c1["id"])[0]["id"] == f1["id"]
        # via la boîte de dialogue : popup nom+taille, le champ s'ajoute avec label + zone de texte à la taille
        from cocoon.ui.character_dialog import CharacterFieldDialog
        dlg = CharacterDialog(p_ch.get_character(c1["id"]), p_ch.list_stickers())
        assert len(dlg._field_rows) == 1
        assert dlg.objectName() == "character_dialog"  # police réduite (10 pt) via QSS
        from PySide6.QtWidgets import QScrollArea as _QSA
        assert any(isinstance(w, _QSA) and w.widgetResizable() for w in dlg.findChildren(_QSA))  # fiche scrollable

        def fill_field_popup(d):
            d.name_edit.setText("Arme")
            d.size_combo.setCurrentIndex(d.size_combo.findData("large"))
            return 1

        with patch.object(CharacterFieldDialog, "exec", fill_field_popup):
            dlg.btn_add_field.click()
        assert len(dlg._field_rows) == 2
        row2 = dlg._field_rows[1]
        assert row2["title"] == "Arme" and row2["size"] == "large"
        from PySide6.QtWidgets import QLineEdit as _QLE, QPlainTextEdit as _QPTE
        assert isinstance(row2["text_edit"], _QPTE) and row2["text_edit"].minimumHeight() == 120  # grand = grande zone

        def fill_field_small(d):
            d.name_edit.setText("Surnom court")
            d.size_combo.setCurrentIndex(d.size_combo.findData("small"))
            return 1

        with patch.object(CharacterFieldDialog, "exec", fill_field_small):
            dlg.btn_add_field.click()
        row3 = dlg._field_rows[2]
        assert row3["size"] == "small" and isinstance(row3["text_edit"], _QLE)  # petit = champ ligne
        row3["text_edit"].setText("Ael")
        dlg._field_rows.pop(2)  # on garde seulement 2 champs pour la suite
        dlg.fields_layout.removeWidget(row3["row"])
        row2["text_edit"].setPlainText("Épée de rubis")
        fields = dlg.apply()["fields"]
        assert len(fields) == 2 and fields[1]["title"] == "Arme" and fields[1]["size"] == "large"
        assert p_ch.set_character_fields(c1["id"], fields) is True
        assert [f["title"] for f in Project.open(root).get_character(c1["id"])["fields"]] == ["Surnom", "Arme"]
        # popup annulée ou nom vide -> aucun champ ajouté
        with patch.object(CharacterFieldDialog, "exec", lambda d: 0):
            dlg.btn_add_field.click()
        assert len(dlg._field_rows) == 2
        # suppression d'une ligne : warning de sécurité (Non = rien ne change, Oui = supprimé)
        dlg2 = CharacterDialog(p_ch.get_character(c1["id"]), p_ch.list_stickers())
        assert len(dlg2._field_rows) == 2
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            dlg2._remove_field_row(dlg2._field_rows[0]["row"])
        assert len(dlg2._field_rows) == 2
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            dlg2._remove_field_row(dlg2._field_rows[0]["row"])
        assert len(dlg2.apply()["fields"]) == 1

        panel.set_project(None)
        assert panel.list.count() == 0 and not panel.btn_add.isEnabled()
        panel.set_project(winCh.project)
        assert panel.list.count() == 1


        assert panel.list.selectionMode() == _QAIV.SelectionMode.NoSelection
        QTest.mouseClick(panel.list.viewport(), Qt.MouseButton.LeftButton, pos=_QPoint(10, 10))
        assert panel.list.selectedItems() == [] and panel.list.currentRow() == -1
        winCh.close_project()
        assert winCh.characters_panel.list.count() == 0

    print("test_characters OK")


if __name__ == "__main__":
    run()
