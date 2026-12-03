"""Autocomplétion façon éditeur de code : popup de suggestions dans l'éditeur dès N lettres tapées (défaut 2).

Source unique : le glossaire « Mots » du projet, fourni par un callable (les mots retirés du glossaire ne sont plus proposés).
↑/↓ navigation, Entrée/Tab insertion, Échap fermeture.
"""

import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QListWidget, QTextEdit

_PREFIX_RE = re.compile(r"[A-Za-zÀ-ÿŒœÆæ'’\-]*$")
MAX_SUGGESTIONS = 12


class WordAutocompleter:
    """Popup de complétion (QListWidget en fenêtre Popup) attaché à un QTextEdit."""

    def __init__(self, editor: QTextEdit, words_getter, enabled_getter, min_chars_getter):
        """`words_getter()` retourne la liste de mots proposés (triée), `enabled_getter()` l'état activé, `min_chars_getter()` le seuil en lettres.

        Le popup est un widget ENFANT du viewport de l'éditeur (et non une fenêtre top-level Popup) :
        le focus clavier reste sur l'éditeur, on peut donc continuer à taper librement pendant que le
        popup filtre ses propositions à chaque lettre.
        """
        self.editor = editor
        self._words_getter = words_getter
        self._enabled_getter = enabled_getter
        self._min_chars_getter = min_chars_getter
        self._viewport = editor.viewport()
        self.popup = QListWidget(self._viewport)
        self.popup.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.popup.setMinimumWidth(160)
        self.popup.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.popup.itemActivated.connect(self._insert_selected)
        self.popup.itemClicked.connect(self._insert_selected)
        self.popup.hide()
        self._prefix = ""

    def current_prefix(self) -> str:
        """Retourne le préfixe de mot en cours de frappe (lettres juste avant le curseur)."""
        cursor = self.editor.textCursor()
        block_text = cursor.block().text()
        pos = cursor.positionInBlock()
        match = _PREFIX_RE.search(block_text[:pos])
        return match.group(0) if match else ""

    def update(self) -> None:
        """Recalcule et affiche le popup si le préfixe atteint le seuil et a des candidats ; sinon le masque."""
        if not self._enabled_getter():
            self.hide()
            return
        prefix = self.current_prefix()
        if len(prefix) < self._min_chars_getter():
            self.hide()
            return
        lowered = prefix.lower()
        candidates = [w for w in self._words_getter() if w.lower().startswith(lowered) and w.lower() != lowered]
        if not candidates:
            self.hide()
            return
        self._prefix = prefix
        self.popup.clear()
        for word in candidates[:MAX_SUGGESTIONS]:
            self.popup.addItem(word)
        self.popup.setCurrentRow(0)
        rect = self.editor.cursorRect()
        self.popup.move(rect.bottomLeft())
        row_h = self.popup.sizeHintForRow(0) or 24
        self.popup.resize(max(160, self.popup.sizeHint().width()), min(self.popup.count(), MAX_SUGGESTIONS) * row_h + 6)
        self.popup.show()
        self.popup.raise_()

    def hide(self) -> None:
        """Masque le popup."""
        self.popup.hide()

    def handle_key(self, event) -> bool:
        """True si la touche est consommée par le popup (navigation ↑/↓, insertion Entrée/Tab, fermeture Échap)."""
        if not self.popup.isVisible():
            return False
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.hide()
            return True
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Tab):
            self._insert_selected(self.popup.currentItem())
            return True
        if key == Qt.Key.Key_Up:
            self.popup.setCurrentRow(max(0, self.popup.currentRow() - 1))
            return True
        if key == Qt.Key.Key_Down:
            self.popup.setCurrentRow(min(self.popup.count() - 1, self.popup.currentRow() + 1))
            return True
        return False

    def _match_first_letter_case(self, word: str) -> str:
        """Recopie la casse de la première lettre tapée (self._prefix) sur la suggestion : « Ae » → « Aeliana », « ae » → « aeliana »."""
        if not self._prefix or not word:
            return word
        first = self._prefix[0]
        if first.isupper():
            return word[0].upper() + word[1:]
        if first.islower():
            return word[0].lower() + word[1:]
        return word

    def _insert_selected(self, item) -> None:
        """Insère la suggestion choisie en remplaçant le préfixe courant (en gardant la casse de sa 1re lettre), puis masque le popup."""
        if item is None:
            return
        cursor = self.editor.textCursor()
        if self._prefix:
            cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, len(self._prefix))
        cursor.insertText(self._match_first_letter_case(item.text()))
        self.hide()
