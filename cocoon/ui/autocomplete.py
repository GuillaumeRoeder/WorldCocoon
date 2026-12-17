"""Autocomplétion façon éditeur de code : popup de suggestions dans l'éditeur dès N lettres tapées (défaut 2).

Source unique : le glossaire « Mots » du projet, fourni par un callable (les mots retirés du glossaire ne sont plus proposés).
Le matching porte sur le segment situé après la dernière apostrophe ou le dernier tiret, ou sur le préfixe entier :
« l'ar » propose « arbre » (insertion « l'arbre »), « porte-mo » propose « porte-monnaie ». Le seuil de lettres
s'applique au segment après le séparateur : « l' » seul n'ouvre rien, il faut 2 lettres après (« l'ab »).
↑/↓ navigation, Entrée/Tab insertion, Échap fermeture.
"""

import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QListWidget, QTextEdit

_PREFIX_RE = re.compile(r"[A-Za-zÀ-ÿŒœÆæ'’\-]*$")
MAX_SUGGESTIONS = 12


def _split_prefix(prefix: str) -> tuple[str, str]:
    """Coupe le préfixe au dernier séparateur (' ’ -) : retourne (partie conservée, segment à compléter).

    « l'a » → (« l' », « a ») ; « arc-b » → (« arc- », « b ») ; « ma » → (« », « ma »).
    """
    for i in range(len(prefix) - 1, -1, -1):
        if prefix[i] in "'’-":
            return prefix[:i + 1], prefix[i + 1:]
    return "", prefix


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
        """Recalcule et affiche le popup si le segment après le dernier séparateur atteint le seuil et a des candidats ; sinon le masque."""
        if not self._enabled_getter():
            self.hide()
            return
        prefix = self.current_prefix()
        _, segment = _split_prefix(prefix)
        if len(segment) < self._min_chars_getter():
            self.hide()
            return
        lowered_seg = segment.lower()
        lowered_full = prefix.lower()
        candidates = [w for w in self._words_getter()
                      if (w.lower().startswith(lowered_seg) or w.lower().startswith(lowered_full))
                      and w.lower() != lowered_seg and w.lower() != lowered_full]
        if not candidates:
            self.hide()
            return
        self._prefix = prefix
        self.popup.clear()
        for word in candidates[:MAX_SUGGESTIONS]:
            self.popup.addItem(word)
        self.popup.setCurrentRow(0)
        rect = self.editor.cursorRect()
        row_h = self.popup.sizeHintForRow(0) or 24
        height = min(self.popup.count(), MAX_SUGGESTIONS) * row_h + 6
        width = max(160, self.popup.sizeHint().width())
        vp = self._viewport
        x = min(rect.left(), max(0, vp.width() - width))
        y = rect.bottom()
        if y + height > vp.height():
            # pas assez de place sous le curseur (bas de page) : le popup remonte au-dessus de la ligne
            y = max(0, rect.top() - height)
        self.popup.setGeometry(x, y, width, height)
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
        """Recopie la casse de la première lettre du segment tapé sur la suggestion : « Ae » → « Aeliana », « ae » → « aeliana », « l'A » → « l'Arbre »."""
        _, segment = _split_prefix(self._prefix)
        if not segment or not word:
            return word
        first = segment[0]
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
        _, segment = _split_prefix(self._prefix)
        word = self._match_first_letter_case(item.text())
        replace_len = len(self._prefix) if word.lower().startswith(self._prefix.lower()) else len(segment)
        if replace_len:
            cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, replace_len)
        cursor.insertText(word)
        self.hide()
