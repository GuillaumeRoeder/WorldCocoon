import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import ensure_app, fresh_window
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from cocoon.core.project import Project


def run() -> None:
    """Tests thématiques offscreen."""
    ensure_app()
    tmp, win, project, n1, n2 = fresh_window()
    with tmp:
        root = tmp.name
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
        # le popup ne s'ouvre qu'en cours de frappe : Échap ferme et une flèche ne le rouvre pas
        QTest.keyClicks(ed, "ma")
        assert ed._autocompleter.popup.isVisible()
        QTest.keyClick(ed, Qt.Key.Key_Escape)
        assert not ed._autocompleter.popup.isVisible()
        QTest.keyClick(ed, Qt.Key.Key_Right)
        assert not ed._autocompleter.popup.isVisible()
        ed.setPlainText("")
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

        # élisions : le matching porte sur le segment après la dernière apostrophe / le dernier tiret,
        # et le seuil compte les lettres APRÈS le séparateur (« l' » et « l'a » seuls n'ouvrent rien, « l'ar » oui)
        ed3 = Editor()
        ed3.resize(600, 400)
        ed3.show()
        QApplication.processEvents()
        ed3.set_autocompleter(WordAutocompleter(ed3, lambda: ["arbre", "Aeliana", "Oneg", "porte-monnaie"], prefs.ac_enabled, prefs.ac_min_chars))
        QTest.keyClicks(ed3, "l'")
        assert not ed3._autocompleter.popup.isVisible()
        QTest.keyClicks(ed3, "a")
        assert not ed3._autocompleter.popup.isVisible()
        QTest.keyClicks(ed3, "r")
        assert ed3._autocompleter.popup.isVisible()
        items = [ed3._autocompleter.popup.item(i).text() for i in range(ed3._autocompleter.popup.count())]
        assert items == ["arbre"]
        QTest.keyClick(ed3, Qt.Key.Key_Return)
        assert ed3.toPlainText() == "l'arbre"
        ed3.setPlainText("")
        QTest.keyClicks(ed3, "d'Ae")
        QTest.keyClick(ed3, Qt.Key.Key_Return)
        assert ed3.toPlainText() == "d'Aeliana"
        # casse insensible à la frappe : « l'On » propose « Oneg » et insère « l'Oneg »
        ed3.setPlainText("")
        QTest.keyClicks(ed3, "l'On")
        assert ed3._autocompleter.popup.isVisible()
        items = [ed3._autocompleter.popup.item(i).text() for i in range(ed3._autocompleter.popup.count())]
        assert items == ["Oneg"]
        QTest.keyClick(ed3, Qt.Key.Key_Return)
        assert ed3.toPlainText() == "l'Oneg"
        ed3.setPlainText("")
        QTest.keyClicks(ed3, "l'on")
        QTest.keyClick(ed3, Qt.Key.Key_Return)
        assert ed3.toPlainText() == "l'oneg"
        ed3.setPlainText("")
        QTest.keyClicks(ed3, "qu'")
        assert not ed3._autocompleter.popup.isVisible()
        QTest.keyClick(ed3, Qt.Key.Key_Escape)
        # tiret : « porte-mo » complète en « porte-monnaie »
        ed3.setPlainText("")
        QTest.keyClicks(ed3, "porte-m")
        assert not ed3._autocompleter.popup.isVisible()
        QTest.keyClicks(ed3, "o")
        assert ed3._autocompleter.popup.isVisible()
        QTest.keyClick(ed3, Qt.Key.Key_Return)
        assert ed3.toPlainText() == "porte-monnaie"

        assert Project.open(root).get_glossary() == []
        win.side.words_edit.setText("Aeliana")
        win.side.words_add_btn.click()
        assert "Aeliana" in Project.open(root).get_glossary()
        assert win.side.words_list.count() == 1
        assert "aeliana" in [w.lower() for w in win._autocomplete_words()]
        win._on_word_remove("Aeliana")
        assert Project.open(root).get_glossary() == []
        assert win.side.words_list.count() == 0

        # glossaire trié par ordre alphabétique, doublons ignorés silencieusement (insensibles à la casse)
        win._on_word_add("Zephyr")
        win._on_word_add("Aeliana")
        win._on_word_add("aeliana")
        assert Project.open(root).get_glossary() == ["Aeliana", "Zephyr"]
        assert win.side.words_list.count() == 2
        # barre de recherche du glossaire toujours visible : filtre en direct, puis tout réaffiché
        assert not win.side.words_search.isHidden()
        win.side.words_search.setText("ael")
        visible = [win.side.words_list.item(i).text() for i in range(2) if not win.side.words_list.item(i).isHidden()]
        assert visible == ["Aeliana"]
        win.side.words_search.setText("")
        assert all(not win.side.words_list.item(i).isHidden() for i in range(2))
        win._on_word_remove("Zephyr")
        win._on_word_remove("Aeliana")
        assert win.side.words_list.count() == 0

        # les mots du glossaire sont ignorés par le correcteur (pas soulignés)
        chk = win._spell_checker
        if chk is not None and chk.active:
            assert chk.check("xylophene") is False
            win._on_word_add("xylophene")
            assert win._spell_checker.check("xylophene") is True
            win._on_word_remove("xylophene")
            assert win._spell_checker.check("xylophene") is False

        # --- autocomplétion = glossaire UNIQUEMENT ---
        win.project.save_document(n2["id"], "<p>mylene mylene mylene</p>")
        assert "mylene" not in [w.lower() for w in win._autocomplete_words()]
        win._on_word_add("mylene")
        assert "mylene" in [w.lower() for w in win._autocomplete_words()]
        win._on_word_remove("mylene")
        assert "mylene" not in [w.lower() for w in win._autocomplete_words()]

    print("test_autocomplete OK")


if __name__ == "__main__":
    run()
