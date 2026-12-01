from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QTreeWidget,
    QVBoxLayout,
    QWidget,
)

from ..core.i18n import tr


class SidePanel(QTabWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.notes_edit = QTextEdit()
        self.addTab(self.notes_edit, tr("tab_notes"))

        wiki_widget = QWidget()
        layout = QVBoxLayout(wiki_widget)
        buttons = QHBoxLayout()
        self.btn_category = QPushButton(tr("new_category"))
        self.btn_note = QPushButton(tr("new_note"))
        buttons.addWidget(self.btn_category)
        buttons.addWidget(self.btn_note)
        layout.addLayout(buttons)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.wiki_tree = QTreeWidget()
        self.wiki_tree.setHeaderHidden(True)
        self.wiki_edit = QTextEdit()
        splitter.addWidget(self.wiki_tree)
        splitter.addWidget(self.wiki_edit)
        layout.addWidget(splitter)
        self.addTab(wiki_widget, tr("tab_wiki"))
