"""Panneau latéral droit : bloc Notes en haut (en-tête « Notes · <node ouvert> », couleur du sticker), puis onglets Wiki (arbre repliable + éditeur rich text) et Glossaire (mots reconnus du projet)."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMenu,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr
from .format_bar import FormatBar
from .tree_widget import VracTree


class SidePanel(QWidget):
    """Panneau latéral droit : bloc Notes en haut (en-tête « Notes · <titre du node ouvert> » avec la couleur de son sticker), puis onglets Wiki et Glossaire en dessous."""

    wordAddRequested = Signal(str)
    wordRemoveRequested = Signal(str)

    def __init__(self, parent=None):
        """Construit le panneau : conteneur Notes (en-tête + éditeur rich text) en haut, puis le QTabWidget Wiki / Glossaire en dessous."""
        super().__init__(parent)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        self.notes_container = QWidget()
        notes_layout = QVBoxLayout(self.notes_container)
        notes_layout.setContentsMargins(4, 4, 4, 0)
        # en-tête du bloc Notes : réglage de la taille de police (persistée par projet)
        notes_header = QHBoxLayout()
        self.note_size_label = QLabel(tr("note_font_size"))
        self.note_size_label.setObjectName("note_size_label")
        self.note_size_box = QSpinBox()
        self.note_size_box.setRange(8, 24)
        self.note_size_box.setSuffix(" pt")
        self.note_size_box.valueChanged.connect(self._on_note_size_changed)
        notes_header.addWidget(self.note_size_label)
        notes_header.addWidget(self.note_size_box)
        notes_header.addStretch(1)
        notes_layout.addLayout(notes_header)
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
        words_layout.addWidget(self.words_list)
        self.tabs.addTab(words_widget, tr("tab_glossary"))
        self.project = None
        self._all_words: list = []  # mots complets du glossaire (avant filtre de recherche)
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
        if menu.exec(self.words_list.viewport().mapToGlobal(pos)) == action_delete:
            self.wordRemoveRequested.emit(item.text())

    def refresh_glossary(self, words: list) -> None:
        """Recrée la liste du glossaire « Mots » et réapplique le filtre de recherche en cours."""
        self._all_words = [str(w) for w in words]
        self.words_list.clear()
        self.words_list.addItems(self._all_words)
        self._filter_words(self.words_search.text())

    def _filter_words(self, text: str) -> None:
        """Filtre en direct les mots affichés selon la recherche (sous-chaîne, insensible à la casse)."""
        needle = (text or "").strip().lower()
        for i in range(self.words_list.count()):
            item = self.words_list.item(i)
            item.setHidden(bool(needle) and needle not in item.text().lower())

    def set_project(self, project) -> None:
        """Affecte le projet courant, renseigne la taille de police des notes et reconstruit les onglets (une note « Note » par défaut si aucune)."""
        self.project = project
        self.note_size_box.blockSignals(True)
        self.note_size_box.setValue(self._note_font_size())
        self.note_size_box.blockSignals(False)
        if project is not None and not project.list_note_tabs():
            project.add_note_tab(tr("tab_notes"))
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
        """Reconstruit les onglets de notes depuis `note_tabs` du projet (l'onglet « + » reste dernier)."""
        self._reloading_tabs = True
        self.notes_tabs.blockSignals(True)
        bar = self.notes_tabs.tabBar()
        for i in range(bar.count() - 1, -1, -1):
            if bar.tabData(i) not in (None, "__add__"):
                self.notes_tabs.removeTab(i)
        self._note_editors.clear()
        if self.project is None:
            return
        for entry in self.project.list_note_tabs():
            self._insert_note_tab(entry)
        self._move_add_tab_last()
        self.notes_tabs.blockSignals(False)
        self._reloading_tabs = False
        first = self._first_note_index()
        if first is not None:
            self.notes_tabs.blockSignals(True)
            self.notes_tabs.setCurrentIndex(first)
            self.notes_tabs.blockSignals(False)

    def _note_font_size(self) -> int:
        """Taille de police des notes (persistée par projet, 13 pt par défaut)."""
        return self.project.get_note_font_size() if self.project is not None else 13

    def _on_note_size_changed(self, size: int) -> None:
        """Change la taille de police de tous les onglets Notes et la persiste dans le projet."""
        if self.project is not None:
            self.project.set_note_font_size(size)
        self._apply_note_font_size(size)

    def _apply_note_font_size(self, size: int) -> None:
        """Applique la taille de police à la police par défaut du document de chaque éditeur de note."""
        for edit in self._note_editors.values():
            font = edit.document().defaultFont()
            font.setPointSize(size)  # c'est la police par défaut du DOCUMENT qui rend le texte
            edit.document().setDefaultFont(font)
            edit.setFont(font)

    def _make_note_tab_widget(self, entry: dict) -> QTextEdit:
        """Crée l'éditeur rich text d'un onglet note (taille réglable, persistée), pré-rempli et persisté à chaque modification."""
        edit = QTextEdit()
        edit.setAcceptRichText(True)
        font = edit.document().defaultFont()
        font.setPointSize(self._note_font_size())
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
        """Clic sur l'onglet « + » : demande un nom et crée la note."""
        if self.notes_tabs.tabBar().tabData(index) != "__add__" or self.project is None or getattr(self, "_reloading_tabs", False):
            return
        name, ok = QInputDialog.getText(self, tr("note_tab_new"), tr("note_tab_name"))
        first = self._first_note_index()
        if first is not None:
            self.notes_tabs.blockSignals(True)
            self.notes_tabs.setCurrentIndex(first)
            self.notes_tabs.blockSignals(False)
        if not ok or not name.strip():
            return
        entry = self.project.add_note_tab(name.strip())
        self._insert_note_tab(entry)
        self._move_add_tab_last()
        idx = self._tab_index_for(entry["id"])
        if idx is not None:
            self.notes_tabs.setCurrentIndex(idx)

    def _on_note_tab_edited(self, tab_id: str, edit: QTextEdit) -> None:
        """Persiste le contenu d'un onglet commentaire modifié."""
        if self.project is not None:
            self.project.set_note_tab_content(tab_id, edit.toHtml())

    def _on_tabbar_context_menu(self, pos) -> None:
        """Clic droit sur une tab de note : « Renommer… » / « Supprimer » (toutes les notes, y compris la 1re)."""
        bar = self.notes_tabs.tabBar()
        index = bar.tabAt(pos)
        if index < 0:
            return
        tab_id = bar.tabData(index)
        if not tab_id or tab_id == "__add__" or self.project is None:
            return
        menu = QMenu(self)
        action_rename = menu.addAction(tr("note_tab_rename"))
        action_delete = menu.addAction(tr("note_tab_delete"))
        action_delete.setEnabled(len(self.project.list_note_tabs()) > 1)  # la dernière note ne se supprime pas
        chosen = menu.exec(bar.mapToGlobal(pos))
        if chosen == action_rename:
            old_name = bar.tabText(index)
            name, ok = QInputDialog.getText(self, tr("note_tab_rename"), tr("note_tab_name"), text=old_name)
            if ok and name.strip() and self.project.rename_note_tab(tab_id, name.strip()):
                bar.setTabText(index, name.strip())
                bar.setTabToolTip(index, name.strip())
        elif chosen == action_delete:
            self.project.remove_note_tab(tab_id)
            self.reload_note_tabs()
