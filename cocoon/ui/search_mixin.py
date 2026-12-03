"""Mixin recherche de la fenêtre principale (v1.6) : barre Ctrl+F de l'éditeur, panneau de recherche
projet (Ctrl+Maj+F) et recherche wiki, avec leurs méthodes de recherche/remplacement."""

from ..core.search import replace_in_documents, search_nodes, search_wiki_nodes, word_at_cursor
from ..core.i18n import tr


class SearchMixin:
    """Méthodes de recherche de MainWindow (find_bar, project_search, wiki_search)."""

    def open_find_bar(self) -> None:
        """Ouvre la barre de recherche de l'éditeur (Ctrl+F), pré-remplie avec le mot sous le curseur."""
        if self.project is None:
            return
        self.find_bar.open_bar(word_at_cursor(self.editor.textCursor()))
        self._place_find_bar()

    def toggle_project_search(self) -> None:
        """Affiche/masque le panneau de recherche projet (Ctrl+Maj+F) au-dessus de l'arbre des nodes."""
        if self.project is None:
            return
        visible = not self.project_search.isVisible()
        self.project_search.setVisible(visible)
        if visible:
            self.project_search.search_edit.setFocus()
            self.project_search.search_edit.selectAll()

    def _on_project_search(self, query: str) -> None:
        """Lance la recherche dans tous les documents du manuscrit et affiche les résultats (node + extrait)."""
        if self.project is None:
            self.project_search.set_results([])
            return
        self.project_search.set_results(search_nodes(self.project, query, self.pending_docs) if query else [])

    def _open_node_from_search(self, doc_id: str) -> None:
        """Ouvre dans l'éditeur le node cliqué dans les résultats de recherche projet, et le sélectionne dans l'arbre."""
        item = self._find_item(doc_id)
        if item is not None:
            self.tree.setCurrentItem(item)
            self._on_tree_clicked(item, 0)

    def _replace_all_in_project(self, query: str, replacement: str) -> None:
        """Remplace `query` par `replacement` dans tous les documents du projet (écrit selon le mode de sauvegarde)."""
        if self.project is None or not query:
            return
        changed = replace_in_documents(self.project, query, replacement, self.pending_docs)
        if not changed:
            return
        for doc_id, (html, _count) in changed.items():
            if self._save_mode() == "auto":
                self.project.save_document(doc_id, html)
            else:
                self.pending_docs[doc_id] = html
        if self.current_doc_id in changed:
            html = changed[self.current_doc_id][0]
            self.editor.blockSignals(True)
            self.editor.setHtml(html)
            self.editor.blockSignals(False)
        total = sum(count for _html, count in changed.values())
        self.project.save()
        self._touch()
        self._on_project_search(query)
        self._update_status()
        self.statusBar().showMessage(tr("replace_done").format(total, len(changed)), 8000)

    def _on_wiki_search(self, query: str) -> None:
        """Lance la recherche dans les contenus des wikinodes et affiche les résultats cliquables."""
        if self.project is None:
            self.side.wiki_search.set_results([])
            return
        self.side.wiki_search.set_results(search_wiki_nodes(self.project, query) if query else [])

    def _open_wiki_from_search(self, wid: str) -> None:
        """Ouvre dans l'éditeur wiki le wikinode cliqué dans les résultats de recherche wiki, et le sélectionne dans l'arbre."""
        item = self.side.wiki_tree.find_item(wid)
        if item is not None:
            self.side.wiki_tree.setCurrentItem(item)
            self._on_wiki_clicked(item, 0)
