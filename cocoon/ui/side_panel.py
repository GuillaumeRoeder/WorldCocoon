from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr
from .tree_widget import WikiTree


class SidePanel(QTabWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.notes_edit = QTextEdit()
        self.addTab(self.notes_edit, tr("tab_notes"))

        wiki_widget = QWidget()
        layout = QVBoxLayout(wiki_widget)
        toolbar = QHBoxLayout()
        self.btn_delete_wiki = QPushButton(tr("delete"))
        toolbar.addWidget(self.btn_delete_wiki)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.wiki_tree = WikiTree()
        self.wiki_edit = QTextEdit()
        splitter.addWidget(self.wiki_tree)
        splitter.addWidget(self.wiki_edit)
        layout.addWidget(splitter)
        self.addTab(wiki_widget, tr("tab_wiki"))
