"""Panneau latéral droit : bloc Notes en haut (en-tête « Notes · <node ouvert> », couleur du sticker), puis onglets Wiki (arbre repliable + éditeur rich text) et Glossaire (mots reconnus du projet)."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLineEdit,
    QListWidget,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from PySide6.QtGui import QTextCharFormat

from ..core.i18n import tr
from . import fit_menu_to_actions
from .chat_panel import ChatPanel
from .format_bar import FormatBar
from .tree_widget import VracTree


class NoteEdit(QTextEdit):
    """QTextEdit d'un onglet Note : le texte collé est remis en texte brut à la police/taille dédiées aux notes (13 pt)."""

    def insertFromMimeData(self, source) -> None:
        """Colle en texte brut puis applique la police par défaut du document (famille + 13 pt) au passage collé."""
        if source.hasText():
            self.insertPlainText(source.text())
            cursor = self.textCursor()  # le texte collé est sélectionné : on lui remet la police des notes
            fmt = QTextCharFormat()
            fmt.setFont(self.document().defaultFont())
            cursor.mergeCharFormat(fmt)
            return
        super().insertFromMimeData(source)


class SidePanel(QWidget):
    """Panneau latéral droit : bloc Notes en haut (en-tête « Notes · <titre du node ouvert> » avec la couleur de son sticker), puis onglets Wiki et Glossaire en dessous."""

    wordAddRequested = Signal(str)
    wordRemoveRequested = Signal(str)
    wordDescriptionChangedRequested = Signal(str, str)

    def __init__(self, parent=None):
        """Construit le panneau : conteneur Notes (en-tête + éditeur rich text) en haut, puis le QTabWidget Wiki / Glossaire en dessous."""
        super().__init__(parent)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        self.notes_container = QWidget()
        notes_layout = QVBoxLayout(self.notes_container)
        notes_layout.setContentsMargins(4, 4, 4, 0)
        # bloc Notes en onglets : toutes les notes sont du même genre (libres), « + » en dernier
        self.notes_tabs = QTabWidget()
        self.notes_tabs.tabBar().setElideMode(Qt.TextElideMode.ElideRight)  # nom tronqué, tooltip = nom complet
        self.notes_tabs.tabBar().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.notes_tabs.tabBar().customContextMenuRequested.connect(self._on_tabbar_context_menu)
        self.notes_tabs.currentChanged.connect(self._on_tab_changed)
        self._add_tab = self.notes_tabs.addTab(QWidget(), tr("note_tab_add"))
        self.notes_tabs.tabBar().setTabData(self._add_tab, "__add__")
        self.notes_tabs.tabBar().setTabToolTip(self._add_tab, tr("note_tab_add"))
        notes_layout.addWidget(self.notes_tabs)
        main_layout.addWidget(self.notes_container)
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        vrac_widget = QWidget()
        layout = QVBoxLayout(vrac_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        header = QHBoxLayout()
        header.setContentsMargins(2, 2, 2, 0)
        self.vrac_toggle = QToolButton()
        self.vrac_toggle.setAutoRaise(True)
        self.vrac_toggle.setToolTip(tr("wiki_toggle"))
        self.vrac_toggle.clicked.connect(self.toggle_vrac_tree)
        header.addWidget(self.vrac_toggle)
        header.addStretch(1)
        layout.addLayout(header)
        self.vrac_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.vrac_tree = VracTree()
        self.vrac_edit = QTextEdit()
        self.vrac_edit.setAcceptRichText(True)
        self.vrac_format_bar = FormatBar(with_paragraph=False)
        self.vrac_format_bar.set_editor(self.vrac_edit)
        vrac_edit_container = QWidget()
        vrac_edit_layout = QVBoxLayout(vrac_edit_container)
        vrac_edit_layout.setContentsMargins(0, 0, 0, 0)
        vrac_edit_layout.addWidget(self.vrac_format_bar)
        vrac_edit_layout.addWidget(self.vrac_edit)
        self.vrac_splitter.addWidget(self.vrac_tree)
        self.vrac_splitter.addWidget(vrac_edit_container)
        self.vrac_splitter.setCollapsible(0, True)  # après les addWidget, sinon warning « Index 0 out of range »
        self.vrac_splitter.setStretchFactor(0, 0)
        self.vrac_splitter.setStretchFactor(1, 1)
        layout.addWidget(self.vrac_splitter)
        # au démarrage, l'arbre du vrac démarre FIN (colonne étroite) pour laisser la place à l'éditeur de texte
        self.vrac_splitter.setSizes([170, 630])
        self.tabs.addTab(vrac_widget, tr("tab_wiki"))
        self._vrac_tree_visible = True
        self._vrac_sizes = None
        self.vrac_toggle.setText("◂")

        words_widget = QWidget()
        words_layout = QVBoxLayout(words_widget)
        words_layout.setContentsMargins(4, 4, 4, 4)
        self.words_search = QLineEdit()
        self.words_search.setPlaceholderText(tr("glossary_search_placeholder"))
        self.words_search.setClearButtonEnabled(True)
        self.words_search.textChanged.connect(self._filter_words)
        words_layout.addWidget(self.words_search)
        row = QHBoxLayout()
        self.words_edit = QLineEdit()
        self.words_edit.setPlaceholderText(tr("words_add_placeholder"))
        self.words_edit.returnPressed.connect(self._emit_add)
        self.words_add_btn = QPushButton(tr("words_add"))
        self.words_add_btn.clicked.connect(self._emit_add)
        row.addWidget(self.words_edit)
        row.addWidget(self.words_add_btn)
        words_layout.addLayout(row)
        self.words_list = QListWidget()
        self.words_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.words_list.customContextMenuRequested.connect(self._on_words_context_menu)
        self.words_list.currentItemChanged.connect(self._on_word_selected)
        words_layout.addWidget(self.words_list)
        self.words_description = QPlainTextEdit()
        self.words_description.setPlaceholderText(tr("glossary_description_placeholder"))
        self.words_description.setMaximumHeight(64)
        self.words_description.setEnabled(False)
        self.words_description.textChanged.connect(self._emit_description)
        words_layout.addWidget(self.words_description)
        self.tabs.addTab(words_widget, tr("tab_glossary"))
        self.chat_panel = ChatPanel()
        self.tabs.addTab(self.chat_panel, tr("tab_chat"))
        self.project = None
        self.current_doc_id: str | None = None  # node dont on affiche les notes
        self._all_entries: list = []  # entrées complètes du glossaire {'term', 'description'} (avant filtre de recherche)
        self._descriptions: dict = {}  # terme (minuscule) -> description
        self._loading_word = False  # garde-fou : ne pas réémettre la description pendant son chargement
        self._note_editors = {}  # tab_id -> QTextEdit
        self._reloading_tabs = False

    def toggle_vrac_tree(self) -> None:
        """Bascule l'affichage de l'arbre wiki : replié sur le côté, la page wiki ouverte prend toute la largeur."""
        self.set_vrac_tree_visible(not self._vrac_tree_visible)

    def set_vrac_tree_visible(self, visible: bool) -> None:
        """Affiche ou masque l'arbre wiki (et met à jour la flèche ◂/▸) ; restaure les tailles du splitter à la réouverture."""
        self._vrac_tree_visible = bool(visible)
        if not self._vrac_tree_visible:
            self._vrac_sizes = self.vrac_splitter.sizes()
        self.vrac_tree.setVisible(self._vrac_tree_visible)
        self.vrac_toggle.setText("◂" if self._vrac_tree_visible else "▸")
        if self._vrac_tree_visible and self._vrac_sizes:
            self.vrac_splitter.setSizes(self._vrac_sizes)

    def _emit_add(self) -> None:
        """Émet wordAddRequested avec le mot saisi (et vide le champ)."""
        text = self.words_edit.text().strip()
        if text:
            self.wordAddRequested.emit(text)
            self.words_edit.clear()

    def _on_words_context_menu(self, pos) -> None:
        """Clic droit sur un mot du glossaire → « Supprimer ce mot »."""
        item = self.words_list.itemAt(pos)
        if item is None:
            return
        menu = QMenu(self)
        action_delete = menu.addAction(tr("words_delete"))
        fit_menu_to_actions(menu)
        if menu.exec(self.words_list.viewport().mapToGlobal(pos)) == action_delete:
            self.wordRemoveRequested.emit(item.text())

    def refresh_glossary(self, entries: list) -> None:
        """Recrée la liste du glossaire « Mots » depuis les entrées {'term', 'description'} du projet
        et réapplique le filtre de recherche en cours."""
        self._all_entries = [dict(e) for e in entries]
        self._descriptions = {str(e.get("term", "")).lower(): str(e.get("description") or "") for e in self._all_entries}
        self.words_list.clear()
        self.words_list.addItems([str(e["term"]) for e in self._all_entries])
        self._filter_words(self.words_search.text())
        self._load_selected_description()

    def _on_word_selected(self, current, previous) -> None:
        """Charge la description du terme sélectionné dans le champ dédié."""
        self._load_selected_description()

    def _load_selected_description(self) -> None:
        """Affiche la description du terme sélectionné (champ désactivé s'il n'y a aucune sélection)."""
        item = self.words_list.currentItem()
        term = item.text() if item is not None else ""
        self._loading_word = True
        self.words_description.setPlainText(self._descriptions.get(term.lower(), "") if term else "")
        self.words_description.setEnabled(bool(term))
        self._loading_word = False

    def _emit_description(self) -> None:
        """Émet wordDescriptionChangedRequested avec le terme sélectionné et sa description (optionnelle)."""
        if self._loading_word:
            return
        item = self.words_list.currentItem()
        if item is None:
            return
        text = self.words_description.toPlainText().strip()
        self._descriptions[item.text().lower()] = text
        self.wordDescriptionChangedRequested.emit(item.text(), text)

    def _filter_words(self, text: str) -> None:
        """Filtre en direct les mots affichés selon la recherche (sous-chaîne, insensible à la casse)."""
        needle = (text or "").strip().lower()
        for i in range(self.words_list.count()):
            item = self.words_list.item(i)
            item.setHidden(bool(needle) and needle not in item.text().lower())

    def set_chat_available(self, available: bool, status: str) -> None:
        """Active/désactive l'onglet Chat IA (grisé si clé absente ou non fonctionnelle) et affiche l'état."""
        idx = self.tabs.indexOf(self.chat_panel)
        if idx >= 0:
            self.tabs.setTabEnabled(idx, available)
        self.chat_panel.set_chat_available(available, status)

    def set_project(self, project) -> None:
        """Affecte le projet courant (aucun node ouvert au départ) et vide les onglets notes."""
        self.project = project
        self.current_doc_id = None
        self.reload_note_tabs()

    def set_current_node(self, doc_id: str | None) -> None:
        """Affiche les notes DU node ouvert (crée une note « Note » par défaut si le node n'en a aucune) ; None = aucun node."""
        self.current_doc_id = doc_id
        if self.project is not None and doc_id is not None and not self.project.list_node_notes(doc_id):
            self.project.add_node_note(doc_id, tr("tab_notes"))
        self.reload_note_tabs()

    def _first_note_index(self) -> int | None:
        """Index de la première tab de note (pas le « + »), ou None s'il n'y en a aucune."""
        bar = self.notes_tabs.tabBar()
        for i in range(bar.count()):
            data = bar.tabData(i)
            if data and data != "__add__":
                return i
        return None

    def _add_tab_index(self) -> int:
        """Index actuel de l'onglet « + » (repéré par tabData, jamais par un index fixe)."""
        bar = self.notes_tabs.tabBar()
        for i in range(bar.count()):
            if bar.tabData(i) == "__add__":
                return i
        return bar.count() - 1

    def reload_note_tabs(self) -> None:
        """Reconstruit les onglets de notes DU node courant (l'onglet « + » reste dernier) ; vide si aucun node ouvert."""
        self._reloading_tabs = True
        self.notes_tabs.blockSignals(True)
        bar = self.notes_tabs.tabBar()
        for i in range(bar.count() - 1, -1, -1):
            if bar.tabData(i) not in (None, "__add__"):
                self.notes_tabs.removeTab(i)
        self._note_editors.clear()
        if self.project is None or self.current_doc_id is None:
            self.notes_tabs.blockSignals(False)
            self._reloading_tabs = False
            return
        for entry in self.project.list_node_notes(self.current_doc_id):
            self._insert_note_tab(entry)
        self._move_add_tab_last()
        self.notes_tabs.blockSignals(False)
        self._reloading_tabs = False
        first = self._first_note_index()
        if first is not None:
            self.notes_tabs.blockSignals(True)
            self.notes_tabs.setCurrentIndex(first)
            self.notes_tabs.blockSignals(False)

    def _make_note_tab_widget(self, entry: dict) -> QTextEdit:
        """Crée l'éditeur rich text d'un onglet note (texte à 13 pt, comme l'éditeur), pré-rempli et persisté à chaque modification."""
        edit = NoteEdit()
        edit.setAcceptRichText(True)
        font = edit.document().defaultFont()
        font.setPointSize(13)  # c'est la police par défaut du DOCUMENT qui rend le texte
        edit.document().setDefaultFont(font)
        edit.setFont(font)
        edit.setHtml(entry.get("content") or "")
        edit.textChanged.connect(lambda e=edit, tid=entry["id"]: self._on_note_tab_edited(tid, e))
        return edit

    def _insert_note_tab(self, entry: dict) -> None:
        """Insère l'onglet note juste avant l'onglet « + », avec nom tronqué (elide) + tooltip complet."""
        edit = self._make_note_tab_widget(entry)
        self._note_editors[entry["id"]] = edit
        idx = self.notes_tabs.insertTab(self._add_tab_index(), edit, entry["name"])
        self.notes_tabs.tabBar().setTabToolTip(idx, entry["name"])
        self.notes_tabs.tabBar().setTabData(idx, entry["id"])

    def _tab_index_for(self, tab_id: str) -> int | None:
        """Index de l'onglet portant ce tab_id, ou None."""
        bar = self.notes_tabs.tabBar()
        for i in range(bar.count()):
            if bar.tabData(i) == tab_id:
                return i
        return None

    def _move_add_tab_last(self) -> None:
        """Replace l'onglet « + » en dernière position."""
        bar = self.notes_tabs.tabBar()
        idx = self._add_tab_index()
        if idx != bar.count() - 1:
            bar.moveTab(idx, bar.count() - 1)

    def _on_tab_changed(self, index: int) -> None:
        """Clic sur l'onglet « + » : demande un nom et crée la note SUR LE node courant."""
        if self.notes_tabs.tabBar().tabData(index) != "__add__" or self.project is None or self.current_doc_id is None or getattr(self, "_reloading_tabs", False):
            return
        name, ok = QInputDialog.getText(self, tr("note_tab_new"), tr("note_tab_name"))
        first = self._first_note_index()
        if first is not None:
            self.notes_tabs.blockSignals(True)
            self.notes_tabs.setCurrentIndex(first)
            self.notes_tabs.blockSignals(False)
        if not ok or not name.strip():
            return
        entry = self.project.add_node_note(self.current_doc_id, name.strip())
        self._insert_note_tab(entry)
        self._move_add_tab_last()
        idx = self._tab_index_for(entry["id"])
        if idx is not None:
            self.notes_tabs.setCurrentIndex(idx)

    def _on_note_tab_edited(self, tab_id: str, edit: QTextEdit) -> None:
        """Persiste le contenu d'une note modifiée (sur le node courant)."""
        if self.project is not None and self.current_doc_id is not None:
            self.project.set_node_note_content(self.current_doc_id, tab_id, edit.toHtml())

    def _on_tabbar_context_menu(self, pos) -> None:
        """Clic droit sur une tab de note : « Renommer… » / « Supprimer » (toutes les notes, y compris la 1re)."""
        bar = self.notes_tabs.tabBar()
        index = bar.tabAt(pos)
        if index < 0:
            return
        tab_id = bar.tabData(index)
        if not tab_id or tab_id == "__add__" or self.project is None or self.current_doc_id is None:
            return
        menu = QMenu(self)
        action_rename = menu.addAction(tr("note_tab_rename"))
        action_delete = menu.addAction(tr("note_tab_delete"))
        action_delete.setEnabled(len(self.project.list_node_notes(self.current_doc_id)) > 1)  # la dernière note du node ne se supprime pas
        chosen = menu.exec(bar.mapToGlobal(pos))
        if chosen == action_rename:
            old_name = bar.tabText(index)
            name, ok = QInputDialog.getText(self, tr("note_tab_rename"), tr("note_tab_name"), text=old_name)
            if ok and name.strip() and self.project.rename_node_note(self.current_doc_id, tab_id, name.strip()):
                bar.setTabText(index, name.strip())
                bar.setTabToolTip(index, name.strip())
        elif chosen == action_delete:
            self.project.remove_node_note(self.current_doc_id, tab_id)
            self.reload_note_tabs()
