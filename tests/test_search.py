import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import ensure_app, fresh_window
from PySide6.QtGui import QTextCursor as _QTC2
from PySide6.QtWidgets import QApplication
from cocoon.ui.tree_widget import ROLE_ID


def run() -> None:
    """Tests thématiques offscreen."""
    ensure_app()
    tmp, win, project, n1, n2 = fresh_window()
    with tmp:
        w1 = win.project.add_wikinode(title="Noms")
        win.project.set_wikinode_content(w1["id"], "<p>note <b>riche</b></p>")
        win._reload_wiki()

        # --- v1.6 : recherche (backend core/search.py) ---
        from cocoon.core.search import (
            excerpt_around,
            find_positions,
            replace_in_documents,
            replace_in_html,
            search_nodes,
            search_wiki_nodes,
        )

        assert find_positions("Bonjour le monde, bonjour !", "bonjour") == [(0, 7), (18, 25)]
        assert find_positions("Bonjour", "bonjour", case_sensitive=True) == []
        assert find_positions("", "x") == [] and find_positions("abc", "") == []
        assert excerpt_around("abcdefghij", 2, 4, radius=2) == "abcdef\u2026"
        new_html, n = replace_in_html("<p>Bonjour <b>monde</b> bonjour</p>", "bonjour", "salut")
        assert n == 2 and "salut" in new_html and "bonjour" not in new_html.lower()
        assert "monde" in new_html and "font-weight" in new_html
        new_html_cs, n_cs = replace_in_html("<p>Bonjour bonjour</p>", "bonjour", "salut", case_sensitive=True)
        assert n_cs == 1 and "Bonjour" in new_html_cs and "salut" in new_html_cs
        assert replace_in_html("<p>abc</p>", "", "x") == ("<p>abc</p>", 0)

        res = search_nodes(win.project, "monde", win.pending_docs)
        assert len(res) == 1 and res[0]["id"] == n2["id"] and res[0]["count"] == 1 and "monde" in res[0]["excerpt"]
        assert search_nodes(win.project, "") == []
        changed = replace_in_documents(win.project, "monde", "terre", win.pending_docs)
        assert list(changed) == [n2["id"]] and changed[n2["id"]][1] == 1 and "terre" in changed[n2["id"]][0]
        res_w = search_wiki_nodes(win.project, "riche")
        assert len(res_w) == 1 and res_w[0]["id"] == w1["id"] and res_w[0]["count"] == 1

        # --- v1.6 : barre de recherche de l'éditeur (Ctrl+F) ---
        assert win.action_find.shortcut().toString() == "Ctrl+F"
        assert win.action_find_project.shortcut().toString() == "Ctrl+Shift+F"
        win.editor.setPlainText("alpha beta alpha gamma alpha")
        win.open_find_bar()
        assert win.find_bar.isVisible()
        win.find_bar.search_edit.setText("alpha")
        assert len(win.find_bar._matches) == 3
        assert win.find_bar.count_label.text() == "1/3"
        assert len(win.editor.extraSelections()) == 3
        win.find_bar.next_match()
        assert win.find_bar.count_label.text() == "2/3"
        win.find_bar.prev_match()
        assert win.find_bar.count_label.text() == "1/3"
        win.find_bar.replace_edit.setText("ALPHA")
        assert win.find_bar.replace_all() == 3
        assert win.editor.toPlainText().count("ALPHA") == 3
        win.editor.setPlainText("un deux un")
        win.find_bar.search_edit.setText("un")
        win.find_bar.replace_edit.setText("X")
        assert win.find_bar.replace_current() == 1
        assert win.editor.toPlainText() == "X deux un"
        win.find_bar.close_bar()
        assert not win.find_bar.isVisible() and win.editor.extraSelections() == []

        # --- v1.6 : recherche projet (Ctrl+Maj+F) + tout remplacer ---
        win.project.save_document(n2["id"], "<p>Le mot rare xylophone43 apparait ici.</p>")
        assert not win.project_search.isVisible()
        win.toggle_project_search()
        assert win.project_search.isVisible()
        win.project_search.search_edit.setText("xylophone43")
        assert win.project_search.results.count() == 1
        win._open_node_from_search(n2["id"])
        assert win.current_doc_id == n2["id"]
        assert win.tree.currentItem() is not None and win.tree.currentItem().data(0, ROLE_ID) == n2["id"]
        win._replace_all_in_project("xylophone43", "remplace99")
        assert "remplace99" in win.project.load_document(n2["id"])
        assert "remplace99" in win.editor.toPlainText()
        win.toggle_project_search()
        assert not win.project_search.isVisible()

        # --- v1.6 : recherche wiki ---
        win._on_wiki_search("riche")
        assert win.side.wiki_search.results.count() == 1
        win._open_wiki_from_search(w1["id"])
        assert win.current_wiki == w1["id"]
        win._on_wiki_search("")
        assert win.side.wiki_search.results.count() == 0

        # --- v1.6 : barre de recherche ancrée EN BAS de la zone d'édition ---
        win.open_find_bar()
        win.resize(1000, 700)
        QApplication.processEvents()
        assert win.find_bar.y() > win.editor_container.height() // 2
        win.find_bar._toggle_replace_row()
        QApplication.processEvents()
        assert win.find_bar.replace_row.isVisible()
        assert win.find_bar.search_edit.width() >= 150
        assert win.find_bar.replace_edit.width() >= 150
        assert win.find_bar.replace_all_btn.width() >= 110
        win.find_bar._toggle_replace_row()
        win.find_bar.close_bar()

        # --- v1.6 : mini-correcteur de confusions (grammaire 100 % local) ---
        from cocoon.core.grammar import grammar_suggestions, neighbors_at

        assert ("à", grammar_suggestions("a", "vais", "paris")[0][1]) == grammar_suggestions("a", "vais", "paris")[0]
        assert grammar_suggestions("a", "il", "mangé") == []
        assert grammar_suggestions("sa", "", "va")[0][0] == "ça"
        assert grammar_suggestions("peu", "il", "")[0][0] == "peut"
        assert grammar_suggestions("parmis")[0][0] == "parmi"
        assert grammar_suggestions("ou")[0][0] == "où"
        assert grammar_suggestions("mange", "il", "") == []
        assert neighbors_at("Je vais a Paris", 8, 1) == ("vais", "Paris")
        win.editor.setPlainText("Je vais a Paris")
        _cur = win.editor.textCursor()
        _idx = win.editor.toPlainText().index(" a ") + 1
        _cur.setPosition(_idx)
        _cur.setPosition(_idx + 1, _QTC2.MoveMode.KeepAnchor)
        win.editor.setTextCursor(_cur)
        _rect = win.editor.cursorRect(_cur)
        _menu = win._build_editor_context_menu(_rect.center())
        _texts = [a.text() for a in _menu.actions()]
        assert any(t.startswith("à") for t in _texts), _texts

    print("test_search OK")


if __name__ == "__main__":
    run()
