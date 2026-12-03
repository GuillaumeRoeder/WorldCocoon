"""Panneau de recherche au-dessus d'un arbre (nodes du manuscrit ou wikinodes) : champ de recherche, liste de
résultats cliquables (node + extrait), et — avec `with_replace` — champ « remplacer par » + « tout remplacer ».
Le calcul des résultats est délégué au parent via le signal searchRequested (backend core/search.py)."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QToolButton, QVBoxLayout, QWidget

from ..core.i18n import tr
from .tree_widget import ROLE_ID


class SearchPanel(QWidget):
    """Barre de recherche d'un arbre : résultats (titre + extrait) cliquables, remplacement projet optionnel."""

    searchRequested = Signal(str)
    resultActivated = Signal(str)
    replaceAllRequested = Signal(str, str)

    def __init__(self, with_replace: bool = False, parent=None):
        """Construit le panneau : ligne de recherche, liste de résultats (masquée si vide), ligne de remplacement."""
        super().__init__(parent)
        self._with_replace = with_replace
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("search_placeholder"))
        self.search_edit.textChanged.connect(self.searchRequested)
        row.addWidget(self.search_edit, 1)
        self.close_btn = QToolButton()
        self.close_btn.setAutoRaise(True)
        self.close_btn.setText("✕")
        self.close_btn.setToolTip(tr("search_close"))
        self.close_btn.clicked.connect(self.hide)
        row.addWidget(self.close_btn)
        layout.addLayout(row)
        self.results = QListWidget()
        self.results.setMaximumHeight(140)
        self.results.hide()
        self.results.itemClicked.connect(self._on_result_clicked)
        layout.addWidget(self.results)
        if with_replace:
            replace_row = QHBoxLayout()
            replace_row.setContentsMargins(0, 0, 0, 0)
            self.replace_edit = QLineEdit()
            self.replace_edit.setPlaceholderText(tr("search_replace_placeholder"))
            replace_row.addWidget(self.replace_edit, 1)
            self.replace_all_btn = QToolButton()
            self.replace_all_btn.setAutoRaise(True)
            self.replace_all_btn.setText(tr("search_replace_all"))
            self.replace_all_btn.clicked.connect(self._emit_replace_all)
            replace_row.addWidget(self.replace_all_btn)
            layout.addLayout(replace_row)

    def retranslate(self) -> None:
        """Met à jour les textes traduits (placeholders, tooltips, bouton)."""
        self.search_edit.setPlaceholderText(tr("search_placeholder"))
        self.close_btn.setToolTip(tr("search_close"))
        if self._with_replace:
            self.replace_edit.setPlaceholderText(tr("search_replace_placeholder"))
            self.replace_all_btn.setText(tr("search_replace_all"))

    def set_results(self, results: list) -> None:
        """Remplit la liste de résultats (dicts {id, title, count, excerpt}) ; la masque s'il n'y en a aucun."""
        self.results.clear()
        for result in results:
            item = QListWidgetItem(f"{result['title']} ({result['count']}) — {result['excerpt']}")
            item.setData(ROLE_ID, result["id"])
            item.setToolTip(result["title"])
            self.results.addItem(item)
        self.results.setVisible(bool(results))

    def clear(self) -> None:
        """Vide le champ et la liste de résultats."""
        self.search_edit.blockSignals(True)
        self.search_edit.clear()
        self.search_edit.blockSignals(False)
        self.results.clear()
        self.results.hide()

    def _on_result_clicked(self, item: QListWidgetItem) -> None:
        """Clic sur un résultat : émet resultActivated avec l'id du node."""
        self.resultActivated.emit(item.data(ROLE_ID))

    def _emit_replace_all(self) -> None:
        """Clic sur « tout remplacer » : émet replaceAllRequested (requête, remplacement)."""
        self.replaceAllRequested.emit(self.search_edit.text(), self.replace_edit.text())
