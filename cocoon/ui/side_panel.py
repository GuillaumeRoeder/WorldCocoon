"""Panneau latéral droit : onglet Notes (note du node courant) + onglet Wiki (arbre de wikinodes + éditeur rich text)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSplitter, QTabWidget, QTextEdit, QVBoxLayout, QWidget

from ..core.i18n import tr
from .format_bar import FormatBar
from .tree_widget import WikiTree


class SidePanel(QTabWidget):
    """Onglets latéraux : notes du document courant et mini-wiki global (wikinodes en rich text)."""

    def __init__(self, parent=None):
        """Construit l'onglet Notes (éditeur riche) et l'onglet Wiki (arbre + barre de formatage + éditeur riche)."""
        super().__init__(parent)
        self.notes_edit = QTextEdit()
        self.notes_edit.setAcceptRichText(True)
        self.addTab(self.notes_edit, tr("tab_notes"))

        wiki_widget = QWidget()
        layout = QVBoxLayout(wiki_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.wiki_tree = WikiTree()
        self.wiki_edit = QTextEdit()
        self.wiki_edit.setAcceptRichText(True)
        self.wiki_format_bar = FormatBar(with_paragraph=False)
        self.wiki_format_bar.set_editor(self.wiki_edit)
        wiki_edit_container = QWidget()
        wiki_edit_layout = QVBoxLayout(wiki_edit_container)
        wiki_edit_layout.setContentsMargins(0, 0, 0, 0)
        wiki_edit_layout.addWidget(self.wiki_format_bar)
        wiki_edit_layout.addWidget(self.wiki_edit)
        splitter.addWidget(self.wiki_tree)
        splitter.addWidget(wiki_edit_container)
        layout.addWidget(splitter)
        self.addTab(wiki_widget, tr("tab_wiki"))
