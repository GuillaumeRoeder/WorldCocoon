"""Panneau latéral droit : onglet Notes (note du node courant) + onglet Wiki (arbre de wikinodes repliable + éditeur rich text)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QSplitter, QTabWidget, QTextEdit, QToolButton, QVBoxLayout, QWidget

from ..core.i18n import tr
from .format_bar import FormatBar
from .tree_widget import WikiTree


class SidePanel(QTabWidget):
    """Onglets latéraux : notes du document courant et mini-wiki global (wikinodes en rich text, arbre repliable via ◂/▸)."""

    def __init__(self, parent=None):
        """Construit l'onglet Notes (éditeur riche) et l'onglet Wiki (flèche ◂/▸ + arbre + barre de formatage + éditeur rich text)."""
        super().__init__(parent)
        self.notes_edit = QTextEdit()
        self.notes_edit.setAcceptRichText(True)
        self.addTab(self.notes_edit, tr("tab_notes"))

        wiki_widget = QWidget()
        layout = QVBoxLayout(wiki_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        header = QHBoxLayout()
        header.setContentsMargins(2, 2, 2, 0)
        self.wiki_toggle = QToolButton()
        self.wiki_toggle.setAutoRaise(True)
        self.wiki_toggle.setToolTip(tr("wiki_toggle"))
        self.wiki_toggle.clicked.connect(self.toggle_wiki_tree)
        header.addWidget(self.wiki_toggle)
        header.addStretch(1)
        layout.addLayout(header)
        self.wiki_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.wiki_splitter.setCollapsible(0, True)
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
        self.wiki_splitter.addWidget(self.wiki_tree)
        self.wiki_splitter.addWidget(wiki_edit_container)
        self.wiki_splitter.setStretchFactor(0, 0)
        self.wiki_splitter.setStretchFactor(1, 1)
        layout.addWidget(self.wiki_splitter)
        self.addTab(wiki_widget, tr("tab_wiki"))
        self._wiki_tree_visible = True
        self._wiki_sizes = None
        self.wiki_toggle.setText("◂")

    def toggle_wiki_tree(self) -> None:
        """Bascule l'affichage de l'arbre wiki : replié sur le côté, la page wiki ouverte prend toute la largeur."""
        self.set_wiki_tree_visible(not self._wiki_tree_visible)

    def set_wiki_tree_visible(self, visible: bool) -> None:
        """Affiche ou masque l'arbre wiki (et met à jour la flèche ◂/▸) ; restaure les tailles du splitter à la réouverture."""
        self._wiki_tree_visible = bool(visible)
        if not self._wiki_tree_visible:
            self._wiki_sizes = self.wiki_splitter.sizes()
        self.wiki_tree.setVisible(self._wiki_tree_visible)
        self.wiki_toggle.setText("◂" if self._wiki_tree_visible else "▸")
        if self._wiki_tree_visible and self._wiki_sizes:
            self.wiki_splitter.setSizes(self._wiki_sizes)
