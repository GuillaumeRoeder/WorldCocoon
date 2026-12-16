"""Barre de recherche flottante de l'éditeur (Ctrl+F, façon VS Code), ancrée en bas à droite de la zone d'édition :
champ + précédent/suivant + compteur « x/y » + remplacement (champ « remplacer par » + remplacer / tout remplacer) ;
toutes les occurrences surlignées dans l'éditeur (extra selections), l'occurrence courante en évidence. Échap ferme."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QKeyEvent, QTextCharFormat, QTextCursor, QTextDocument
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QToolButton, QVBoxLayout, QWidget, QTextEdit

from ..core.i18n import tr

COLOR_MATCH = QColor(255, 213, 79, 90)
COLOR_CURRENT = QColor(255, 152, 0, 170)


class FindBar(QWidget):
    """Barre de recherche de l'éditeur : surlignage des occurrences + navigation + remplacement."""

    closed = Signal()

    def __init__(self, parent=None):
        """Construit la barre (ligne recherche + ligne remplacement repliable), cachée par défaut."""
        super().__init__(parent)
        self._editor: QTextEdit | None = None
        self._matches: list = []
        self._current = -1
        self.setObjectName("find_bar")
        self.setMinimumWidth(360)  # barre large dès l'ouverture (Ctrl+F), même sans la ligne de remplacement
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        layout.setSpacing(2)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.toggle_replace = QToolButton()
        self.toggle_replace.setAutoRaise(False)
        self.toggle_replace.setText("▸")
        self.toggle_replace.clicked.connect(self._toggle_replace_row)
        row.addWidget(self.toggle_replace)
        self.search_edit = QLineEdit()
        self.search_edit.setMinimumWidth(160)
        self.search_edit.setPlaceholderText(tr("search_placeholder"))
        self.search_edit.textChanged.connect(self.research)
        self.search_edit.returnPressed.connect(self.next_match)
        row.addWidget(self.search_edit, 1)
        self.case_toggle = QToolButton()
        self.case_toggle.setAutoRaise(False)
        self.case_toggle.setCheckable(True)
        self.case_toggle.setText("Aa")
        self.case_toggle.toggled.connect(self.research)
        row.addWidget(self.case_toggle)
        self.prev_btn = QToolButton()
        self.prev_btn.setAutoRaise(False)
        self.prev_btn.setText("▲")
        self.prev_btn.clicked.connect(self.prev_match)
        row.addWidget(self.prev_btn)
        self.next_btn = QToolButton()
        self.next_btn.setAutoRaise(False)
        self.next_btn.setText("▼")
        self.next_btn.clicked.connect(self.next_match)
        row.addWidget(self.next_btn)
        self.count_label = QLabel("0/0")
        self.count_label.setMinimumWidth(48)
        row.addWidget(self.count_label)
        self.close_btn = QToolButton()
        self.close_btn.setAutoRaise(False)
        self.close_btn.setText("✕")
        self.close_btn.clicked.connect(self.close_bar)
        row.addWidget(self.close_btn)
        layout.addLayout(row)
        replace_row = QHBoxLayout()
        replace_row.setContentsMargins(0, 0, 0, 0)
        self.replace_edit = QLineEdit()
        self.replace_edit.setPlaceholderText(tr("search_replace_placeholder"))
        replace_row.addWidget(self.replace_edit, 1)
        self.replace_btn = QToolButton()
        self.replace_btn.setAutoRaise(False)
        self.replace_btn.setMinimumWidth(90)
        self.replace_btn.setText(tr("search_replace"))
        self.replace_btn.clicked.connect(self.replace_current)
        replace_row.addWidget(self.replace_btn)
        self.replace_all_btn = QToolButton()
        self.replace_all_btn.setAutoRaise(False)
        self.replace_all_btn.setMinimumWidth(120)
        self.replace_all_btn.setText(tr("search_replace_all"))
        self.replace_all_btn.clicked.connect(self.replace_all)
        replace_row.addWidget(self.replace_all_btn)
        self.replace_row = QWidget()
        self.replace_row.setLayout(replace_row)
        self.replace_row.hide()
        layout.addWidget(self.replace_row)
        self.hide()
        self.retranslate()

    def retranslate(self) -> None:
        """Met à jour les textes traduits (placeholders, tooltips, boutons)."""
        self.search_edit.setPlaceholderText(tr("search_placeholder"))
        self.replace_edit.setPlaceholderText(tr("search_replace_placeholder"))
        self.replace_btn.setText(tr("search_replace"))
        self.replace_all_btn.setText(tr("search_replace_all"))
        self.prev_btn.setToolTip(tr("search_previous"))
        self.next_btn.setToolTip(tr("search_next"))
        self.case_toggle.setToolTip(tr("search_match_case"))
        self.close_btn.setToolTip(tr("search_close"))
        self.toggle_replace.setToolTip(tr("search_toggle_replace"))

    def set_editor(self, editor: QTextEdit) -> None:
        """Attache l'éditeur (QTextEdit) dans lequel chercher."""
        self._editor = editor

    def _flags(self) -> QTextDocument.FindFlags:
        """Flags de recherche QTextDocument selon le bouton « Aa » (casse)."""
        flags = QTextDocument.FindFlag(0)
        if self.case_toggle.isChecked():
            flags |= QTextDocument.FindFlag.FindCaseSensitively
        return flags

    def open_bar(self, prefill: str = "") -> None:
        """Affiche la barre, pré-remplit le champ avec `prefill` (mot sous le curseur), lance la recherche."""
        if prefill:
            self.search_edit.setText(prefill)
        self.show()
        self.raise_()
        self.search_edit.setFocus()
        self.search_edit.selectAll()
        self.research()

    def close_bar(self) -> None:
        """Ferme la barre : masque, efface les surlignages, rend le focus à l'éditeur."""
        self.hide()
        if self._editor is not None:
            self._editor.set_find_selections([])  # n'efface que les surlignages de recherche, pas les commentaires
            self._editor.setFocus()
        self.closed.emit()

    def research(self) -> None:
        """Recalcule toutes les occurrences dans le document courant et met à jour surlignage + compteur."""
        if self._editor is None:
            return
        query = self.search_edit.text()
        doc = self._editor.document()
        self._matches = []
        if query:
            cursor = doc.find(query, 0, self._flags())
            while not cursor.isNull():
                self._matches.append((cursor.selectionStart(), cursor.selectionEnd()))
                cursor = doc.find(query, cursor, self._flags())
        editor_pos = self._editor.textCursor().position()
        self._current = -1
        for index, (start, _end) in enumerate(self._matches):
            if start >= editor_pos:
                self._current = index
                break
        if self._current == -1 and self._matches:
            self._current = 0
        self._update_highlights()
        self._update_label()

    def next_match(self) -> None:
        """Sélectionne l'occurrence suivante (boucle)."""
        self._go(1)

    def prev_match(self) -> None:
        """Sélectionne l'occurrence précédente (boucle)."""
        self._go(-1)

    def _go(self, direction: int) -> None:
        """Navigue vers le match courant + direction (modulo le nombre de matches) et le sélectionne dans l'éditeur."""
        if not self._matches or self._editor is None:
            return
        self._current = (self._current + direction) % len(self._matches)
        start, end = self._matches[self._current]
        cursor = QTextCursor(self._editor.document())
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        self._editor.setTextCursor(cursor)
        self._update_highlights()
        self._update_label()

    def replace_current(self) -> int:
        """Remplace l'occurrence courante par le texte du champ « remplacer par » ; retourne 1 si fait, sinon 0."""
        if self._editor is None or not self._matches or self._current < 0:
            return 0
        start, end = self._matches[self._current]
        cursor = QTextCursor(self._editor.document())
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        cursor.insertText(self.replace_edit.text())
        self.research()
        return 1

    def replace_all(self) -> int:
        """Remplace toutes les occurrences du document courant ; retourne le nombre de remplacements."""
        if self._editor is None:
            return 0
        query = self.search_edit.text()
        if not query:
            return 0
        doc = self._editor.document()
        flags = self._flags()
        count = 0
        cursor = doc.find(query, 0, flags)
        while not cursor.isNull():
            cursor.insertText(self.replace_edit.text())
            count += 1
            cursor = doc.find(query, cursor, flags)
        if count:
            self.research()
        return count

    def _update_highlights(self) -> None:
        """Surligne toutes les occurrences (extra selections) ; l'occurrence courante en couleur vive."""
        if self._editor is None:
            return
        selections = []
        for index, (start, end) in enumerate(self._matches):
            selection = QTextEdit.ExtraSelection()
            cursor = QTextCursor(self._editor.document())
            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            selection.cursor = cursor
            char_format = QTextCharFormat()
            char_format.setBackground(COLOR_CURRENT if index == self._current else COLOR_MATCH)
            selection.format = char_format
            selections.append(selection)
        self._editor.set_find_selections(selections)

    def _update_label(self) -> None:
        """Met à jour le compteur « x/y » (occurrence courante / total)."""
        current = self._current + 1 if self._current >= 0 else 0
        self.count_label.setText(f"{current}/{len(self._matches)}")

    def _toggle_replace_row(self) -> None:
        """Déploie/replie la ligne de remplacement, recalcule la taille de la barre et la repositionne en bas à droite."""
        visible = not self.replace_row.isVisible()
        self.replace_row.setVisible(visible)
        self.toggle_replace.setText("▾" if visible else "▸")
        self.adjustSize()
        parent = self.parentWidget()
        if parent is not None:
            self.move(parent.width() - self.width() - 8, parent.height() - self.height() - 8)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Échap ferme la barre (si l'événement arrive jusqu'ici)."""
        if event.key() == Qt.Key.Key_Escape:
            self.close_bar()
            return
        super().keyPressEvent(event)
